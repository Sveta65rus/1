import { randomUUID } from "node:crypto";
import { once } from "node:events";
import { afterAll, beforeAll, describe, expect, it } from "vitest";
import { Pool } from "pg";
import { createGameState, type GameState } from "../../src/game/engine/state.js";
import { createInitialDeal } from "../../src/game/engine/deal.js";
import type { InitialDeal } from "../../src/game/engine/types.js";
import { runDurakMigrations } from "../../src/database/migrations.js";
import { createDurakRuntime } from "../../src/runtime.js";
import { PostgresDurakStore } from "../../src/rooms/postgres-durak-store.js";
import { PostgresDurakLobbyStore } from "../../src/rooms/durak-lobby-store.js";
import type { TurnDeadline } from "../../src/rooms/turn-clock.js";

const connectionString = process.env.DATABASE_URL;
const integration = Boolean(connectionString);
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
    const room = await lobbyStore.createRoom({ ownerUserId: owner, visibility: "public", capacity: 2 });
    lobbyRoomIds.push(room.roomId);

    const joins = await Promise.all([
      lobbyStore.joinByCode(first, room.joinCode),
      lobbyStore.joinByCode(second, room.joinCode),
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
    const room = await lobbyStore.createRoom({ ownerUserId: owner, visibility: "public", capacity: 2 });
    lobbyRoomIds.push(room.roomId);
    const joined = await lobbyStore.joinByCode(guest, room.joinCode);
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
    const room = await lobbyStore.createRoom({ ownerUserId: owner, visibility: "public", capacity: 2 });
    lobbyRoomIds.push(room.roomId);
    expect((await lobbyStore.joinByCode(guest, room.joinCode))?.playerCount).toBe(2);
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
});

void suite;
