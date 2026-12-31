import { randomUUID } from "node:crypto";
import { once } from "node:events";
import { afterAll, beforeAll, describe, expect, it } from "vitest";
import { Pool } from "pg";
import { WebSocket } from "ws";
import { createGameState, type GameState } from "../../src/game/engine/state.js";
import { createInitialDeal } from "../../src/game/engine/deal.js";
import type { InitialDeal } from "../../src/game/engine/types.js";
import { runDurakMigrations } from "../../src/database/migrations.js";
import { createDurakRuntime } from "../../src/runtime.js";
import { createHmac } from "node:crypto";
import { DurakRoomCoordinator } from "../../src/rooms/durak-room-coordinator.js";
import { PostgresDurakStore } from "../../src/rooms/postgres-durak-store.js";
import { PostgresDurakLobbyStore } from "../../src/rooms/durak-lobby-store.js";
import type { TurnDeadline } from "../../src/rooms/turn-clock.js";

const connectionString = process.env.DATABASE_URL;
const integration = Boolean(connectionString);
// In CI a missing database must fail the run instead of silently skipping the suite.
if (process.env.CI && !integration) throw new Error("DATABASE_URL is required in CI");
const suite = describe.skipIf(!integration)("PostgreSQL Durak integration", () => {
  const pool = new Pool({ ...(connectionString ? { connectionString } : {}), max: 8, connectionTimeoutMillis: 5_000 });
  const store = new PostgresDurakStore(pool);
  const lobbyStore = new PostgresDurakLobbyStore(pool);
  const roomIds: string[] = [];
  const lobbyRoomIds: string[] = [];

  const card = (id: string, suit: "hearts" | "diamonds" | "clubs" | "spades", rank: 6 | 7) => ({
    id, suit, rank,
  });
  const initialState = (): GameState => createGameState({
    players: [
      { playerId: "player-a", hand: [card("a6", "hearts", 6)] },
      { playerId: "player-b", hand: [card("b7", "clubs", 7)] },
    ],
    drawPile: [],
    trumpCard: card("trump", "spades", 6),
    trumpSuit: "spades",
  } satisfies InitialDeal, {
    mode: "throw-in",
    attackerId: "player-a",
    defenderId: "player-b",
  });

  function roomId(): string {
    const id = "it-" + randomUUID();
    roomIds.push(id);
    return id;
  }

  function deadline(id: string, version = 0): TurnDeadline {
    return {
      roomId: id,
      playerId: "player-a",
      stateVersion: version,
      timeoutId: "timeout-" + randomUUID(),
      deadlineAt: Date.now() + 60_000,
      leaseUntil: null,
    };
  }

  beforeAll(async () => {
    await runDurakMigrations(pool);
  }, 30_000);

  afterAll(async () => {
    for (const id of lobbyRoomIds) {
      await pool.query("DELETE FROM durak_turn_deadlines WHERE room_id = $1", [id]);
      await pool.query("DELETE FROM durak_rooms WHERE room_id = $1", [id]);
      await pool.query("DELETE FROM durak_lobby_rooms WHERE room_id = $1", [id]);
    }
    for (const id of roomIds) {
      await pool.query("DELETE FROM durak_turn_deadlines WHERE room_id = $1", [id]);
      await pool.query("DELETE FROM durak_rooms WHERE room_id = $1", [id]);
    }
    await pool.end();
  });

  it("boots the composed PostgreSQL runtime and serves its health endpoint", async () => {
    const runtime = await createDurakRuntime({
      databaseUrl: connectionString!,
      turnTimeoutMs: 60_000,
      gateway: {
        authenticate: async () => null,
        getRoomPolicy: async () => null,
        verifyPassword: () => false,
        allowedOrigins: ["https://game.glika.example"],
      },
    });
    try {
      runtime.server.listen(0, "127.0.0.1");
      await once(runtime.server, "listening");
      const address = runtime.server.address();
      if (!address || typeof address === "string") throw new Error("Missing runtime test address");
      const response = await fetch(`http://127.0.0.1:${address.port}/health`);
      expect(response.status).toBe(200);
      expect(await response.json()).toEqual({ status: "ok", service: "glika-durak" });
    } finally {
      await runtime.close();
    }
  });

  it("applies migrations idempotently", async () => {
    const result = await runDurakMigrations(pool);
    expect(result.applied).toEqual([]);
    expect(result.skipped).toContain("001_turn_deadlines.sql");
    expect(result.skipped).toContain("002_durable_rooms.sql");
    expect(result.skipped).toContain("003_public_lobby.sql");
  });

  it("commits room, event journal and initial deadline transactionally", async () => {
    const id = roomId();
    const initialDeadline = deadline(id);
    const created = await store.createRoom(id, initialState(), initialDeadline);

    expect(created.version).toBe(0);
    expect((await store.loadRoom(id))?.state.players).toHaveLength(2);
    expect((await store.getDeadline(id))?.timeoutId).toBe(initialDeadline.timeoutId);
    expect(await store.listActiveRooms()).toContain(id);
  });

  it("serializes concurrent commands and deduplicates a retried commandId", async () => {
    const id = roomId();
    const state = initialState();
    await store.createRoom(id, state);

    const sameCommand = await Promise.all([
      store.commitTransition({
        roomId: id, commandId: "same-command", expectedVersion: 0,
        nextState: state, events: [],
      }),
      store.commitTransition({
        roomId: id, commandId: "same-command", expectedVersion: 0,
        nextState: state, events: [],
      }),
    ]);
    expect(sameCommand.map((result) => result.status).sort()).toEqual(["committed", "duplicate"]);

    const competing = await Promise.all([
      store.commitTransition({
        roomId: id, commandId: "competing-a", expectedVersion: 1,
        nextState: state, events: [],
      }),
      store.commitTransition({
        roomId: id, commandId: "competing-b", expectedVersion: 1,
        nextState: state, events: [],
      }),
    ]);
    expect(competing.map((result) => result.status).sort()).toEqual(["committed", "version-conflict"]);
    expect((await store.loadRoom(id))?.version).toBe(2);
    expect(await store.getRoomEvents(id)).toHaveLength(2);
  });


  it("serializes concurrent last-seat lobby joins and claims the complete table once", async () => {
    const owner = "lobby-owner-" + randomUUID();
    const first = "lobby-first-" + randomUUID();
    const second = "lobby-second-" + randomUUID();
    const room = await lobbyStore.createRoom({ ownerUserId: owner, capacity: 2 });
    lobbyRoomIds.push(room.roomId);

    const joins = await Promise.all([
      lobbyStore.joinRoom(first, room.roomId),
      lobbyStore.joinRoom(second, room.roomId),
    ]);
    expect(joins.filter(Boolean)).toHaveLength(1);
    const started = await lobbyStore.claimStart(room.roomId);
    expect(started).not.toBeNull();
    expect(started).toHaveLength(2);
    expect(started).toContain(owner);
    expect([first, second].filter((id) => started?.includes(id))).toHaveLength(1);
    expect(await lobbyStore.claimStart(room.roomId)).toBeNull();

    await lobbyStore.markActive(room.roomId);
    expect(await lobbyStore.getRoomMembership(room.roomId, owner)).toBe(true);
    expect(await lobbyStore.getRoomMembership(room.roomId, "not-a-seat")).toBe(false);
    expect(await lobbyStore.getActiveRoomPolicy(room.roomId)).toEqual({
      visibility: "public", mode: "throw-in", capacity: 2,
    });
  });

  it("recovers a lobby interrupted after claiming start but before game creation", async () => {
    const owner = "recover-owner-" + randomUUID();
    const guest = "recover-guest-" + randomUUID();
    const room = await lobbyStore.createRoom({ ownerUserId: owner, capacity: 2 });
    lobbyRoomIds.push(room.roomId);
    const joined = await lobbyStore.joinRoom(guest, room.roomId);
    expect(joined?.playerCount).toBe(2);
    expect(await lobbyStore.claimStart(room.roomId)).toEqual([owner, guest]);

    // Simulate process death at the dangerous boundary: lobby status is
    // "starting", but no durable engine room has been inserted yet.
    expect(await store.loadRoom(room.roomId)).toBeNull();

    const runtime = await createDurakRuntime({
      databaseUrl: connectionString!,
      turnTimeoutMs: 60_000,
      gateway: {
        authenticate: async () => null,
        getRoomPolicy: async () => null,
        verifyPassword: () => false,
        allowedOrigins: ["https://game.glika.example"],
      },
    });
    try {
      expect((await store.loadRoom(room.roomId))?.state.players.map((player) => player.id)).toEqual([owner, guest]);
      expect(await lobbyStore.getRoomMembership(room.roomId, owner)).toBe(true);
      expect(await lobbyStore.getRoomMembership(room.roomId, guest)).toBe(true);
      expect(await lobbyStore.getActiveRoomPolicy(room.roomId)).toEqual({
        visibility: "public", mode: "throw-in", capacity: 2,
      });
      expect(await store.getDeadline(room.roomId)).not.toBeNull();
    } finally {
      await runtime.close();
    }
  });

  it("reconciles an already-created durable game without dealing a second hand", async () => {
    const owner = "recover-existing-owner-" + randomUUID();
    const guest = "recover-existing-guest-" + randomUUID();
    const room = await lobbyStore.createRoom({ ownerUserId: owner, capacity: 2 });
    lobbyRoomIds.push(room.roomId);
    expect((await lobbyStore.joinRoom(guest, room.roomId))?.playerCount).toBe(2);
    expect(await lobbyStore.claimStart(room.roomId)).toEqual([owner, guest]);

    const originalState = createGameState(createInitialDeal([owner, guest]), {
      mode: "throw-in",
      attackerId: owner,
      defenderId: guest,
      allowOtherPlayersThrowIn: true,
    });
    const originalDeadline: TurnDeadline = {
      roomId: room.roomId, playerId: owner, stateVersion: 0,
      timeoutId: "recovery-existing-" + randomUUID(),
      deadlineAt: Date.now() + 60_000, leaseUntil: null,
    };
    await store.createRoom(room.roomId, originalState, originalDeadline);
    const originalHand = originalState.players.map((player) => player.hand.map((item) => item.id));

    const runtime = await createDurakRuntime({
      databaseUrl: connectionString!,
      turnTimeoutMs: 60_000,
      gateway: {
        authenticate: async () => null,
        getRoomPolicy: async () => null,
        verifyPassword: () => false,
        allowedOrigins: ["https://game.glika.example"],
      },
    });
    try {
      const recovered = await store.loadRoom(room.roomId);
      expect(recovered?.version).toBe(0);
      expect(recovered?.state.players.map((player) => player.hand.map((item) => item.id))).toEqual(originalHand);
      expect((await store.getDeadline(room.roomId))?.timeoutId).toBe(originalDeadline.timeoutId);
      expect(await lobbyStore.getRoomMembership(room.roomId, owner)).toBe(true);
    } finally {
      await runtime.close();
    }
  });

  it("runs a public guest lobby from room creation through private WebSocket hands", async () => {
    const secret = "integration-guest-secret-that-is-long-enough-32";
    const origin = "https://game.glika.example";
    const runtime = await createDurakRuntime({
      databaseUrl: connectionString!,
      turnTimeoutMs: 60_000,
      gateway: {
        authenticate: async () => null,
        getRoomPolicy: async () => null,
        verifyPassword: () => false,
        allowedOrigins: [origin],
        guestSessionSecret: secret,
      },
    });
    const sockets: WebSocket[] = [];
    try {
      runtime.server.listen(0, "127.0.0.1");
      await once(runtime.server, "listening");
      const address = runtime.server.address();
      if (!address || typeof address === "string") throw new Error("Missing runtime test address");
      const base = `http://127.0.0.1:${address.port}`;
      const headers = { origin, "content-type": "application/json" };
      const issueGuest = async () => {
        const response = await fetch(`${base}/auth/guest`, { method: "POST", headers: { origin } });
        expect(response.status).toBe(201);
        return await response.json() as { token: string; userId: string };
      };
      const owner = await issueGuest();
      const second = await issueGuest();

      const created = await fetch(`${base}/lobby/rooms`, {
        method: "POST", headers: { ...headers, authorization: `Bearer ${owner.token}` },
        body: JSON.stringify({ capacity: 2 }),
      });
      expect(created.status).toBe(201);
      const createdBody = await created.json() as { room: { roomId: string; status: string } };
      const roomId = createdBody.room.roomId;
      lobbyRoomIds.push(roomId);
      expect(createdBody.room.status).toBe("waiting");

      const joined = await fetch(`${base}/lobby/join`, {
        method: "POST", headers: { ...headers, authorization: `Bearer ${second.token}` },
        body: JSON.stringify({ roomId: createdBody.room.roomId }),
      });
      expect(joined.status).toBe(200);
      expect(await joined.json()).toMatchObject({ room: { roomId, status: "active", playerCount: 2 } });

      for (const guest of [owner, second]) {
        const entered = await fetch(`${base}/lobby/enter`, {
          method: "POST", headers: { ...headers, authorization: `Bearer ${guest.token}` },
          body: JSON.stringify({ roomId }),
        });
        expect(entered.status).toBe(200);
      }

      const connectGuest = async (token: string) => {
        const socket = new WebSocket(`ws://127.0.0.1:${address.port}/ws?token=${encodeURIComponent(token)}`, { origin });
        sockets.push(socket);
        await once(socket, "open");
        socket.send(JSON.stringify({ type: "join", roomId }));
        return await new Promise<Record<string, unknown>>((resolve, reject) => {
          const timer = setTimeout(() => reject(new Error("Timed out waiting for private room snapshot")), 5_000);
          const onMessage = (data: WebSocket.RawData) => {
            const message = JSON.parse(data.toString()) as Record<string, unknown>;
            if (message.type === "room.joined") {
              clearTimeout(timer);
              socket.off("message", onMessage);
              resolve(message);
            } else if (message.type === "error") {
              clearTimeout(timer);
              socket.off("message", onMessage);
              reject(new Error(String(message.code)));
            }
          };
          socket.on("message", onMessage);
        });
      };

      const [ownerJoined, secondJoined] = await Promise.all([
        connectGuest(owner.token),
        connectGuest(second.token),
      ]);
      expect(ownerJoined.type).toBe("room.joined");
      expect(secondJoined.type).toBe("room.joined");
      const ownerView = ownerJoined.view as { you: { id: string; hand: Array<{ id: string }> }; players: Array<Record<string, unknown>> };
      const secondView = secondJoined.view as { you: { id: string; hand: Array<{ id: string }> }; players: Array<Record<string, unknown>> };
      expect(ownerView.you.id).toBe(owner.userId);
      expect(secondView.you.id).toBe(second.userId);
      expect(ownerView.you.hand).toHaveLength(6);
      expect(secondView.you.hand).toHaveLength(6);
      expect(ownerView.you.hand.map((item) => item.id)).not.toEqual(secondView.you.hand.map((item) => item.id));
      expect(ownerView.players.find((player) => player.id === second.userId)).toMatchObject({ handCount: 6 });
      expect(ownerView.players.find((player) => player.id === second.userId)).not.toHaveProperty("hand");
      expect(secondView.players.find((player) => player.id === owner.userId)).toMatchObject({ handCount: 6 });
      expect(secondView.players.find((player) => player.id === owner.userId)).not.toHaveProperty("hand");
    } finally {
      for (const socket of sockets) {
        if (socket.readyState === WebSocket.OPEN || socket.readyState === WebSocket.CONNECTING) socket.terminate();
      }
      await runtime.close();
    }
  });

  it("records both players as offline when they disconnect at the same moment", async () => {
    const id = roomId();
    await store.createRoom(id, initialState(), deadline(id));
    const coordinator = new DurakRoomCoordinator(store, { turnTimeoutMs: 60_000 });
    const drop = async (playerId: string) => {
      for (let attempt = 0; attempt < 5; attempt += 1) {
        const result = await coordinator.setPlayerConnected(id, playerId, false, randomUUID());
        if (result.status !== "version-conflict") return;
      }
    };
    await Promise.all([drop("player-a"), drop("player-b")]);
    coordinator.stop();
    const room = await store.loadRoom(id);
    expect(room?.state.players.map((player) => player.connected)).toEqual([false, false]);
    expect(room?.version).toBe(2);
    expect((await store.getDeadline(id))?.stateVersion).toBe(2);
  });

  it("closes an abandoned waiting table and queues a newcomer for the next game", async () => {
    let time = Date.now();
    const lobby = new PostgresDurakLobbyStore(pool, () => time);
    const empty = await lobby.createRoom({ ownerUserId: "solo", capacity: 4 });
    lobbyRoomIds.push(empty.roomId);
    await lobby.leaveRoom("solo", empty.roomId);
    expect((await lobby.listPublicRooms(100)).map((room) => room.roomId)).not.toContain(empty.roomId);

    const table = await lobby.createRoom({ ownerUserId: "first", capacity: 4 });
    lobbyRoomIds.push(table.roomId);
    await lobby.joinRoom("second", table.roomId);
    await lobby.joinRoom("third", table.roomId);
    await lobby.leaveRoom("second", table.roomId);
    expect((await lobby.joinRoom("fourth", table.roomId))?.playerCount).toBe(3);

    const players = await lobby.claimStart(table.roomId, 2);
    expect(players).toEqual(["first", "third", "fourth"]);
    const coordinator = new DurakRoomCoordinator(store, { turnTimeoutMs: 60_000 });
    await coordinator.createRoom(table.roomId, createGameState(createInitialDeal(players!), {
      mode: "throw-in", attackerId: "first", defenderId: "third",
    }));
    await lobby.markActive(table.roomId);
    expect((await lobby.listPublicRooms(100)).map((room) => room.roomId)).toContain(table.roomId);
    // севший во время партии получает место, но не карты
    expect((await lobby.joinRoom("late", table.roomId))?.playerCount).toBe(4);
    expect((await coordinator.getGame(table.roomId))?.playerIds).not.toContain("late");
    expect(await lobby.touchSeat(table.roomId, "late")).toMatchObject({ playerCount: 4 });
    expect(await coordinator.nextGame(table.roomId, createGameState(createInitialDeal(["first", "late"]), {
      mode: "throw-in", attackerId: "first", defenderId: "late",
    }), randomUUID())).toBe(true);
    expect((await coordinator.getGame(table.roomId))?.playerIds).not.toContain("late");

    // после окончания партии раздаётся новая, уже с ним
    const finished = (await store.loadRoom(table.roomId))!;
    await store.commitTransition({
      roomId: table.roomId, commandId: randomUUID(), expectedVersion: finished.version,
      nextState: { ...finished.state, phase: "finished" }, events: [], deadline: null,
    });
    time += 60_000;
    for (const id of ["first", "third", "late"]) await lobby.touchSeat(table.roomId, id);
    const present = await lobby.keepPresentPlayers(table.roomId);
    expect(present).toEqual(["first", "third", "late"]);
    expect(await coordinator.nextGame(table.roomId, createGameState(createInitialDeal(present), {
      mode: "throw-in", attackerId: "first", defenderId: "third",
    }), randomUUID())).toBe(true);
    expect((await coordinator.getGame(table.roomId))?.playerIds).toContain("late");
    expect(await coordinator.removePlayer(table.roomId, "third", randomUUID())).toBe(true);
    await lobby.leaveRoom("third", table.roomId);
    expect((await store.loadRoom(table.roomId))?.state.players.map((player) => player.id)).not.toContain("third");
    expect(await lobby.getRoomMembership(table.roomId, "third")).toBe(false);
    expect(await lobby.getRoomMembership(table.roomId, "late")).toBe(true);
    coordinator.stop();

    const silent = await lobby.createRoom({ ownerUserId: "gone", capacity: 2 });
    lobbyRoomIds.push(silent.roomId);
    time += 3 * 60_000;
    expect((await lobby.listPublicRooms(100)).map((room) => room.roomId)).not.toContain(silent.roomId);
    expect(await lobby.touchSeat(silent.roomId, "gone")).toBeNull();
  });

  it("marks a private table and keeps only the hash of its code", async () => {
    const room = await lobbyStore.createRoom({ ownerUserId: "host", capacity: 2, codeHash: "abc" });
    lobbyRoomIds.push(room.roomId);
    expect(room.private).toBe(true);
    expect(await lobbyStore.getCodeHash(room.roomId)).toBe("abc");
    const listed = (await lobbyStore.listPublicRooms(100)).find((entry) => entry.roomId === room.roomId);
    expect(listed).toMatchObject({ private: true });
    expect(listed).not.toHaveProperty("codeHash");
  });

  it("atomically grants a due timeout lease to only one worker", async () => {
    const id = roomId();
    const due: TurnDeadline = { ...deadline(id), deadlineAt: Date.now() - 1_000 };
    await store.createRoom(id, initialState(), due);

    const claims = await Promise.all([
      store.claimDue(due, Date.now(), Date.now() + 15_000),
      store.claimDue(due, Date.now(), Date.now() + 15_000),
    ]);
    expect(claims.filter(Boolean)).toHaveLength(1);
    await store.release(due);
    expect(await store.claimDue(due, Date.now(), Date.now() + 15_000)).toBe(true);
    await store.complete(due);
    expect(await store.getDeadline(id)).toBeNull();
  });

  it("returns private reconnect snapshots and replays events after a sequence", async () => {
    const id = roomId();
    const state = initialState();
    await store.createRoom(id, state, deadline(id));
    await store.commitTransition({
      roomId: id,
      commandId: "reconnect-event",
      expectedVersion: 0,
      nextState: state,
      events: [],
      deadline: { ...deadline(id, 1) },
    });

    const snapshot = await store.getReconnectSnapshot(id, "player-a");
    expect(snapshot?.view.you.hand.map((item) => item.id)).toEqual(["a6"]);
    expect(snapshot?.view.players.find((player) => player.id === "player-b")).not.toHaveProperty("hand");
    expect(snapshot?.view).not.toHaveProperty("drawPile");
    expect(snapshot?.deadline?.stateVersion).toBe(1);
    await expect(store.getReconnectSnapshot(id, "intruder")).rejects.toThrow("Player is not a member");
    expect(await store.getRoomEvents(id, 0)).toHaveLength(1);
  });

  it("remembers a player by key and counts finished games and walk-outs", async () => {
    const origin = "https://game.glika.example";
    const runtime = await createDurakRuntime({
      databaseUrl: connectionString!,
      turnTimeoutMs: 60_000,
      gateway: {
        authenticate: async () => null, getRoomPolicy: async () => null, verifyPassword: () => false,
        allowedOrigins: [origin], guestSessionSecret: "profile-test-".repeat(4),
      },
    });
    try {
      runtime.server.listen(0, "127.0.0.1");
      await once(runtime.server, "listening");
      const address = runtime.server.address();
      if (!address || typeof address === "string") throw new Error("Missing runtime test address");
      const post = async (path: string, body: unknown, token?: string) => {
        const response = await fetch(`http://127.0.0.1:${address.port}${path}`, {
          method: "POST", body: JSON.stringify(body),
          headers: { origin, "content-type": "application/json", ...(token ? { authorization: `Bearer ${token}` } : {}) },
        });
        return { status: response.status, body: await response.json() as any };
      };
      const a = (await post("/auth/guest", {})).body;
      const b = (await post("/auth/guest", {})).body;
      const saved = (await post("/lobby/profile", { name: "  Анна  " }, a.token)).body.profile;
      expect(saved).toMatchObject({ name: "Анна", games: 0, losses: 0, butterflies: 200 });
      expect(saved.key).toMatch(/^[0-9A-Z]{4}(-[0-9A-Z]{4}){4}$/);
      expect((await post("/lobby/profile", { name: "Аня" }, a.token)).body.profile).not.toHaveProperty("key");
      await post("/lobby/profile", { name: "Борис" }, b.token);

      // another device: the key alone brings the same player back, however it is typed
      const back = await post("/auth/guest", { profileKey: saved.key.toLowerCase().replace(/-/g, " ") });
      expect(back.body.userId).toBe(a.userId);
      expect((await post("/auth/guest", { profileKey: "0000-0000-0000-0000-0000" })).status).toBe(404);

      const deal = (): GameState => createGameState(createInitialDeal([a.userId, b.userId]),
        { mode: "throw-in", attackerId: a.userId, defenderId: b.userId });
      const score = async (token: string) => (await post("/lobby/profile", {}, token)).body.profile;

      // A plays the game to its end and loses; B wins
      const first = roomId();
      await store.createRoom(first, deal());
      const finished: GameState = { ...deal(), phase: "finished", loserId: a.userId, winnerIds: [b.userId] };
      for (const commandId of ["end", "end"]) {
        await store.commitTransition({ roomId: first, commandId, expectedVersion: 0, nextState: finished, events: [] });
      }
      expect(await score(a.token)).toMatchObject({ games: 1, losses: 1, butterflies: 210 });
      expect(await score(b.token)).toMatchObject({ games: 1, losses: 0, butterflies: 220 });

      // B walks out with cards in hand: that is B's loss
      const second = roomId();
      const state = deal();
      await store.createRoom(second, state);
      const coordinator = new DurakRoomCoordinator(store, { turnTimeoutMs: 60_000 });
      await coordinator.removePlayer(second, b.userId, "walk-out");
      expect(await score(b.token)).toMatchObject({ games: 2, losses: 1, butterflies: 220 });
      expect(await score(a.token)).toMatchObject({ games: 2, losses: 1, butterflies: 230 });

      await post("/lobby/profile/delete", {}, a.token);
      // deleting starts over: the next visit is a new, empty profile
      expect(await score(a.token)).toMatchObject({ games: 0, butterflies: 200 });
      expect((await post("/auth/guest", { profileKey: saved.key })).status).toBe(404);
    } finally {
      await runtime.close();
    }
  });

  it("charges for smileys, refuses anything else and slows chatter", async () => {
    const origin = "https://game.glika.example";
    let clock = Date.now();
    const runtime = await createDurakRuntime({
      databaseUrl: connectionString!,
      turnTimeoutMs: 60_000,
      gateway: {
        authenticate: async () => null, getRoomPolicy: async () => null, verifyPassword: () => false,
        allowedOrigins: [origin], guestSessionSecret: "chat-test-".repeat(4), now: () => clock,
      },
    });
    const sockets: WebSocket[] = [];
    try {
      runtime.server.listen(0, "127.0.0.1");
      await once(runtime.server, "listening");
      const address = runtime.server.address();
      if (!address || typeof address === "string") throw new Error("Missing runtime test address");
      const post = async (path: string, body: unknown, token?: string) => (await fetch(`http://127.0.0.1:${address.port}${path}`, {
        method: "POST", body: JSON.stringify(body),
        headers: { origin, "content-type": "application/json", ...(token ? { authorization: `Bearer ${token}` } : {}) },
      })).json() as Promise<any>;
      {
        const guests = [await post("/auth/guest", {}), await post("/auth/guest", {})];
        for (const guest of guests) await post("/lobby/profile", {}, guest.token);
        const roomId = (await post("/lobby/rooms", { capacity: 2 }, guests[0].token)).room.roomId;
        lobbyRoomIds.push(roomId);
        roomIds.push(roomId);
        await post("/lobby/join", { roomId }, guests[1].token);
        const inbox: any[][] = [[], []];
        const seated = guests.map((guest, index) => {
          const socket = new WebSocket(`ws://127.0.0.1:${address.port}/ws?token=${guest.token}`, { origin });
          sockets.push(socket);
          socket.on("message", (data) => inbox[index]!.push(JSON.parse(String(data))));
          socket.on("open", () => socket.send(JSON.stringify({ type: "join", roomId })));
          return socket;
        });
        const next = async (index: number, type: string) => {
          for (let i = 0; i < 200; i += 1) {
            const found = inbox[index]!.findIndex((message) => message.type === type);
            if (found >= 0) return inbox[index]!.splice(found, 1)[0];
            await new Promise((resolve) => setTimeout(resolve, 10));
          }
          throw new Error(`no ${type}`);
        };
        for (const index of [0, 1]) await next(index, "room.joined");
        const say = (kind: string, value: string) => { clock += 4_000; seated[0]!.send(JSON.stringify({ type: "chat", roomId, kind, value })); };

        say("sticker", "turtle");
        expect(await next(1, "chat")).toMatchObject({ from: guests[0].userId, kind: "sticker", value: "turtle" });
        expect(await next(0, "wallet")).toMatchObject({ butterflies: 190 });
        say("text", "привет");
        expect(await next(0, "error")).toMatchObject({ code: "CHAT_VIP_ONLY" });
        for (const [kind, value] of [["phrase", "Удачи!"], ["emoji", "текст"]] as const) {
          say(kind, value);
          expect(await next(0, "error")).toMatchObject({ code: "INVALID_MESSAGE" });
        }

        clock += 4_000;
        seated[0]!.send(JSON.stringify({ type: "chat", roomId, kind: "emoji", value: "👍" }));
        seated[0]!.send(JSON.stringify({ type: "chat", roomId, kind: "emoji", value: "👍" }));
        expect(await next(0, "error")).toMatchObject({ code: "CHAT_TOO_FAST" });

        await pool.query("UPDATE durak_profiles SET butterflies = 5 WHERE user_id = $1", [guests[0].userId]);
        say("emoji", "🔥");
        expect(await next(0, "error")).toMatchObject({ code: "NOT_ENOUGH_BUTTERFLIES" });
      }
    } finally {
      for (const socket of sockets) socket.close();
      await runtime.close();
    }
  });

  it("opens GlikaVIP by a one-time pass and only while the subscription is live", async () => {
    const origin = "https://game.glika.example";
    const secret = "vip-test-".repeat(4);
    const paid = new Set<string>(["web:1"]);
    const runtime = await createDurakRuntime({
      databaseUrl: connectionString!,
      turnTimeoutMs: 60_000,
      gateway: {
        authenticate: async () => null, getRoomPolicy: async () => null, verifyPassword: () => false,
        allowedOrigins: [origin], guestSessionSecret: "vip-guest-".repeat(4),
        vip: { secret, check: async (subject) => paid.has(subject) ? Date.now() + 3_600_000 : 0 },
      },
    });
    const sockets: WebSocket[] = [];
    try {
      runtime.server.listen(0, "127.0.0.1");
      await once(runtime.server, "listening");
      const address = runtime.server.address();
      if (!address || typeof address === "string") throw new Error("Missing runtime test address");
      const call = async (path: string, body: unknown, token?: string) => {
        const response = await fetch(`http://127.0.0.1:${address.port}${path}`, {
          method: body === null ? "GET" : "POST", ...(body === null ? {} : { body: JSON.stringify(body) }),
          headers: { origin, "content-type": "application/json", ...(token ? { authorization: `Bearer ${token}` } : {}) },
        });
        return { status: response.status, body: await response.json() as any };
      };
      const pass = (sub: string, key = secret) => {
        const body = Buffer.from(JSON.stringify({ sub, exp: Math.floor(Date.now() / 1000) + 600, n: randomUUID() })).toString("base64url");
        return `${body}.${createHmac("sha256", key).update(body).digest("base64url")}`;
      };
      const guest = async () => (await call("/auth/guest", {})).body as { token: string; userId: string };
      const [a, b, c] = [await guest(), await guest(), await guest()];

      expect((await call("/lobby/rooms", { capacity: 2, vip: true }, a.token)).status).toBe(403);
      expect((await call("/lobby/vip", { pass: pass("web:1", "x".repeat(32)) }, a.token)).status).toBe(403);
      const first = pass("web:1");
      expect((await call("/lobby/vip", { pass: first }, a.token)).body).toEqual({ vip: true });
      expect((await call("/lobby/vip", { pass: first }, b.token)).body).toEqual({ error: "PASS_USED" });
      expect((await call("/lobby/vip", { pass: pass("web:2") }, c.token)).body).toEqual({ vip: false });

      const created = await call("/lobby/rooms", { capacity: 2, vip: true, mode: "transfer", secondTrump: true }, a.token);
      expect(created.body.room).toMatchObject({ vip: true, mode: "transfer", secondTrump: true });
      const roomId = created.body.room.roomId;
      lobbyRoomIds.push(roomId);
      roomIds.push(roomId);
      expect((await call("/lobby/rooms", null, b.token)).body.rooms.map((room: any) => room.roomId)).not.toContain(roomId);
      expect((await call("/lobby/join", { roomId }, b.token)).body).toEqual({ error: "VIP_REQUIRED" });

      // the subscription moves to a second profile and leaves the first one
      paid.add("web:3");
      await call("/lobby/vip", { pass: pass("web:3") }, b.token);
      expect((await call("/lobby/join", { roomId }, b.token)).status).toBe(200);
      const game = await store.loadRoom(roomId);
      expect(game!.state.rules.mode).toBe("transfer");
      expect(game!.state.secondTrump!.revealed).toBe(false);

      const inbox: any[] = [];
      for (const player of [a, b]) {
        const socket = new WebSocket(`ws://127.0.0.1:${address.port}/ws?token=${player.token}`, { origin });
        sockets.push(socket);
        socket.on("message", (data) => inbox.push({ to: player.userId, ...JSON.parse(String(data)) }));
        socket.on("open", () => socket.send(JSON.stringify({ type: "join", roomId })));
      }
      const wait = async (match: (message: any) => boolean) => {
        for (let i = 0; i < 300; i += 1) {
          const found = inbox.find(match);
          if (found) return found;
          await new Promise((resolve) => setTimeout(resolve, 10));
        }
        throw new Error("message did not arrive");
      };
      for (const player of [a, b]) await wait((m) => m.to === player.userId && m.type === "room.joined");
      sockets[0]!.send(JSON.stringify({ type: "chat", roomId, kind: "text", value: "  ну   держись " }));
      expect(await wait((m) => m.to === b.userId && m.type === "chat")).toMatchObject({ value: "ну держись" });
      sockets[1]!.send(JSON.stringify({ type: "chat", roomId, kind: "text", value: "это уже три" }));
      expect(await wait((m) => m.to === b.userId && m.type === "error")).toMatchObject({ code: "INVALID_MESSAGE" });
      sockets[1]!.send(JSON.stringify({ type: "chat", roomId, kind: "emoji", value: "🔥" }));
      await wait((m) => m.to === a.userId && m.type === "chat" && m.value === "🔥");
      expect(inbox.filter((m) => m.type === "wallet")).toHaveLength(0);

      // the Chinese table: four seats at most, its options are stored, moves go over the socket
      expect((await call("/lobby/rooms", { capacity: 5, vip: true, mode: "chinese" }, a.token)).status).toBe(400);
      const chinese = await call("/lobby/rooms", { capacity: 2, vip: true, mode: "chinese", secondTrump: true, chinese: { packs: 2, single: true, fast: true } }, a.token);
      expect(chinese.body.room).toMatchObject({ mode: "chinese", secondTrump: false });
      const chineseId = chinese.body.room.roomId;
      lobbyRoomIds.push(chineseId);
      roomIds.push(chineseId);
      expect((await call("/lobby/join", { roomId: chineseId }, b.token)).status).toBe(200);
      const dealt = (await store.loadRoom(chineseId))!.state;
      expect(dealt.chinese).toMatchObject({ single: true, fast: true, pile: [] });
      expect(dealt.chinese!.packs[a.userId]).toHaveLength(2);
      const mover = dealt.attackerId === a.userId ? 0 : 1;
      const players = [a, b];
      sockets[mover]!.send(JSON.stringify({ type: "join", roomId: chineseId }));
      const joined = await wait((m) => m.to === players[mover]!.userId && m.type === "room.joined" && m.roomId === chineseId);
      const cardId = joined.view.you.hand[0].id;
      sockets[mover]!.send(JSON.stringify({ type: "action", roomId: chineseId, commandId: randomUUID(), expectedVersion: joined.version, action: { type: "play", cardIds: [cardId] } }));
      for (let i = 0; i < 300 && (await store.loadRoom(chineseId))!.version === joined.version; i += 1) await new Promise((resolve) => setTimeout(resolve, 10));
      const moved = (await store.loadRoom(chineseId))!.state;
      // a queen of spades would go straight to the discard pile
      expect([...moved.chinese!.pile, ...moved.discardPile].map((entry) => entry.id)).toEqual([cardId]);
    } finally {
      for (const socket of sockets) socket.close();
      await runtime.close();
    }
  });
});

void suite;
