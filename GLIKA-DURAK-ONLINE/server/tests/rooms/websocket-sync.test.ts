import { once } from "node:events";
import { afterEach, describe, expect, it, vi } from "vitest";
import { WebSocket } from "ws";
import { DurakRoomCoordinator } from "../../src/rooms/durak-room-coordinator.js";
import { createDurakGateway } from "../../src/rooms/durak-gateway.js";
import type { PlayerView } from "../../src/game/engine/state.js";
import { game } from "../helpers/game.js";
import { MemoryDurakStore } from "../helpers/memory-store.js";

interface Message {
  type: string;
  code?: string;
  version: number;
  view: PlayerView;
  events?: { type: string }[];
}

const closers: Array<() => Promise<void>> = [];
afterEach(async () => {
  for (const close of closers.splice(0)) await close();
});

/** Real gateway, coordinator, engine and sockets; only PostgreSQL is in memory. */
async function start(turnTimeoutMs = 60_000, abandonAfterMs = 120_000) {
  const store = new MemoryDurakStore();
  const coordinator = new DurakRoomCoordinator(store, { turnTimeoutMs });
  const gateway = createDurakGateway({
    coordinator,
    abandonAfterMs,
    authenticate: async (request) => ({ userId: String(request.headers["x-user"]) }),
    getRoomPolicy: async () => ({ visibility: "public", mode: "throw-in", capacity: 3 }),
    verifyPassword: () => false,
    allowedOrigins: ["https://game.glika.example"],
  });
  await coordinator.createRoom("room", game(
    { a: "h6 c6 d9", b: "h7 h8 d10", c: "d6 c9 c10" },
    { drawPile: "h9 h10 h11" },
  ));
  gateway.server.listen(0, "127.0.0.1");
  await once(gateway.server, "listening");
  const address = gateway.server.address();
  if (!address || typeof address === "string") throw new Error("Missing address");
  closers.push(async () => {
    coordinator.stop();
    await gateway.close();
  });

  const join = async (userId: string, name?: string) => {
    const socket = new WebSocket(`ws://127.0.0.1:${address.port}/ws`, { headers: { "x-user": userId } });
    const inbox: Message[] = [];
    let read = 0;
    socket.on("message", (data) => inbox.push(JSON.parse(data.toString()) as Message));
    await once(socket, "open");
    const client = {
      socket,
      send: (message: unknown) => socket.send(JSON.stringify(message)),
      /** Next not-yet-consumed message matching the predicate. */
      async next(predicate: (message: Message) => boolean = () => true): Promise<Message> {
        return vi.waitFor(() => {
          const index = inbox.findIndex((message, i) => i >= read && predicate(message));
          if (index < 0) throw new Error("No matching message yet");
          read = index + 1;
          return inbox[index]!;
        }, { timeout: 3_000, interval: 5 });
      },
      action: (commandId: string, expectedVersion: number, action: unknown) =>
        client.send({ type: "action", roomId: "room", commandId, expectedVersion, action }),
    };
    client.send({ type: "join", roomId: "room", ...(name === undefined ? {} : { name }) });
    await client.next((message) => message.type === "room.joined");
    return client;
  };
  const connect = (userId: string) =>
    new WebSocket(`ws://127.0.0.1:${address.port}/ws`, { headers: { "x-user": userId } });
  return { store, connect, join, version: () => store.rooms.get("room")!.version };
}

const connected = (message: Message, id: string) =>
  message.view.players.find((player) => player.id === id)!.connected;

describe("WebSocket synchronization", () => {
  it("delivers the same version to every player, each with only their own hand", async () => {
    const room = await start();
    const a = await room.join("a");
    const b = await room.join("b");
    const version = room.version();
    a.action("attack", version, { type: "attack", cardId: "h6" });
    for (const [client, id] of [[a, "a"], [b, "b"]] as const) {
      const state = await client.next((message) => message.version === version + 1);
      expect(state.view.you.id).toBe(id);
      expect(state.view.table).toHaveLength(1);
      expect(state.view.players.every((player) => !("hand" in player))).toBe(true);
    }
  });

  it("applies a repeated command only once", async () => {
    const room = await start();
    const a = await room.join("a");
    const version = room.version();
    a.action("attack", version, { type: "attack", cardId: "h6" });
    await a.next((message) => message.version === version + 1);
    a.action("attack", version, { type: "attack", cardId: "h6" });
    const repeated = await a.next();
    expect(repeated).toMatchObject({ type: "room.state", version: version + 1 });
    expect(room.version()).toBe(version + 1);
    expect(room.store.rooms.get("room")!.state.table).toHaveLength(1);
  });

  it("answers a stale version with a conflict and the fresh state", async () => {
    const room = await start();
    const a = await room.join("a");
    const version = room.version();
    a.action("stale", version - 1, { type: "attack", cardId: "h6" });
    const conflict = await a.next((message) => message.type === "room.conflict");
    expect(conflict.version).toBe(version);
    expect(conflict.view.you.hand).toHaveLength(3);
    expect(room.version()).toBe(version);
  });

  it("reports an illegal move without changing the room", async () => {
    const room = await start();
    const b = await room.join("b");
    const version = room.version();
    b.action("cheat", version, { type: "attack", cardId: "h7" });
    expect(await b.next((message) => message.type === "error")).toMatchObject({ code: "REQUEST_FAILED" });
    expect(room.version()).toBe(version);
  });

  it("tells the others that a player disconnected, with a usable version", async () => {
    const room = await start();
    const a = await room.join("a");
    const b = await room.join("b");
    b.socket.close();
    const state = await a.next((message) => message.type === "room.state" && !connected(message, "b")
      && message.version === room.version());
    a.action("after-drop", state.version, { type: "attack", cardId: "h6" });
    expect(await a.next()).toMatchObject({ type: "room.state", version: state.version + 1 });
  });

  it("restores the seat and hand when the player comes back", async () => {
    const room = await start();
    const a = await room.join("a");
    const b = await room.join("b");
    b.socket.close();
    await a.next((message) => message.type === "room.state" && !connected(message, "b"));
    await room.join("b");
    const state = await a.next((message) => message.type === "room.state" && connected(message, "b"));
    expect(state.view.players.find((player) => player.id === "b")!.handCount).toBe(3);
  });

  it("keeps a player online while another of their tabs is open", async () => {
    const room = await start();
    const first = await room.join("a");
    await room.join("a");
    const version = room.version();
    first.socket.close();
    await once(first.socket, "close");
    await new Promise((resolve) => setTimeout(resolve, 100));
    expect(room.version()).toBe(version);
  });

  it("retries marking a player offline after losing a version race", async () => {
    const room = await start();
    const a = await room.join("a");
    const b = await room.join("b");
    vi.spyOn(room.store, "setPlayerConnected").mockResolvedValueOnce({ status: "version-conflict", current: null });
    b.socket.close();
    await a.next((message) => message.type === "room.state" && !connected(message, "b"));
  });

  it("marks a player offline when their socket closes during the join", async () => {
    const room = await start();
    const reconnect = room.store.reconnectPlayer.bind(room.store);
    let release = () => {};
    const gate = new Promise<void>((resolve) => { release = resolve; });
    const spy = vi.spyOn(room.store, "reconnectPlayer").mockImplementation(async (...args) => {
      await gate;
      return reconnect(...args);
    });
    const socket = room.connect("b");
    await once(socket, "open");
    socket.send(JSON.stringify({ type: "join", roomId: "room" }));
    await vi.waitFor(() => expect(spy).toHaveBeenCalled());
    socket.close();
    await once(socket, "close");
    release();
    await vi.waitFor(() => expect(
      room.store.rooms.get("room")!.state.players.find((player) => player.id === "b")!.connected,
    ).toBe(false));
  });

  it("closes a game that everybody has left, and keeps one with a player in it", async () => {
    const room = await start(1_000, 0);
    const a = await room.join("a");
    await a.next((message) => message.events?.some((event) => event.type === "turn-timed-out") === true);
    expect(room.store.rooms.get("room")!.state.phase).not.toBe("finished");
    a.socket.close();
    await vi.waitFor(() => expect(room.store.rooms.get("room")!.state.phase).toBe("finished"), { timeout: 4_000 });
    expect(room.store.deadlines.has("room")).toBe(false);
  });

  it("shows chosen names to the table, trimmed and without control characters", async () => {
    const room = await start();
    const a = await room.join("a", "  Аня\u202e \n из   Южно-Сахалинска ");
    await room.join("b");
    const state = await a.next((message) => message.type === "room.state" && connected(message, "b"));
    expect(state.view.players.map((player) => (player as { name?: string }).name))
      .toEqual(["Аня из Южно-Саха", undefined, undefined]);
  });

  it("pushes the result of a server timeout to connected players", async () => {
    const room = await start(1_000);
    const a = await room.join("a");
    const state = await a.next((message) => message.events?.some((event) => event.type === "turn-timed-out") === true);
    expect(state.view.attackerId).toBe("b");
    expect(state.version).toBe(room.version());
  });
});
