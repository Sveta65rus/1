import { afterEach, describe, expect, it, vi } from "vitest";
import { once } from "node:events";
import { WebSocket } from "ws";
import { createDurakGateway } from "../../src/rooms/durak-gateway.js";
import type { DurakRoomCoordinator } from "../../src/rooms/durak-room-coordinator.js";
import type { GameEvent, PlayerView } from "../../src/game/engine/state.js";
import type { RoomAccessPolicy } from "../../src/rooms/access.js";

const privateView = (userId: string): PlayerView => ({
  phase: "attack",
  you: { id: userId, hand: [{ id: userId + "-card", suit: "hearts", rank: 6 }] },
  players: [
    { id: userId, handCount: 1, connected: true },
    { id: "other", handCount: 1, connected: true },
  ],
  attackerId: userId,
  defenderId: "other",
  trumpCard: { id: "trump", suit: "spades", rank: 6 },
  trumpSuit: "spades",
  trumpCardAvailable: true,
  table: [],
  drawPileCount: 2,
  discardCount: 0,
  winnerIds: [],
  loserId: null,
});

const policy: RoomAccessPolicy = { visibility: "public", mode: "throw-in", capacity: 2 };

function makeCoordinator() {
  const calls: Array<{ method: string; args: unknown[] }> = [];
  const snapshot = (userId: string) => ({
    room: { roomId: "room-1", version: 3, state: {} as never, updatedAt: 1 },
    view: privateView(userId),
    deadline: { roomId: "room-1", playerId: "user-1", stateVersion: 3, timeoutId: "t-3", deadlineAt: 99_000 },
  });
  const coordinator = {
    reconnect: vi.fn(async (_roomId: string, userId: string) => {
      calls.push({ method: "reconnect", args: [_roomId, userId] });
      return { status: "committed" as const, roomVersion: 3, view: privateView(userId), deadline: snapshot(userId).deadline };
    }),
    getPlayerSnapshot: vi.fn(async (_roomId: string, userId: string) => snapshot(userId)),
    submitAction: vi.fn(async (input: { roomId: string; playerId: string; commandId: string; expectedVersion: number; action: unknown }) => {
      calls.push({ method: "submitAction", args: [input.playerId, input.commandId, input.action] });
      return {
        status: "committed" as const,
        roomVersion: 4,
        view: privateView(input.playerId),
        events: [{ type: "card-attacked", playerId: input.playerId, card: { id: "public", suit: "hearts", rank: 6 } }] as GameEvent[],
      };
    }),
    setPlayerConnected: vi.fn(async (...args: unknown[]) => {
      calls.push({ method: "setPlayerConnected", args });
      return { status: "committed" as const, room: {} as never };
    }),
  };
  return { coordinator: coordinator as unknown as DurakRoomCoordinator, calls };
}

async function startGateway(guestSessionSecret?: string) {
  const { coordinator, calls } = makeCoordinator();
  const gateway = createDurakGateway({
    coordinator,
    authenticate: async (request) => request.headers.authorization === "Bearer valid"
      ? { userId: "user-1" }
      : null,
    getRoomPolicy: async (roomId) => roomId === "room-1" ? policy : null,
    verifyPassword: () => false,
    allowedOrigins: ["https://game.glika.example"],
    ...(guestSessionSecret ? { guestSessionSecret } : {}),
  });
  gateway.server.listen(0, "127.0.0.1");
  await once(gateway.server, "listening");
  const address = gateway.server.address();
  if (!address || typeof address === "string") throw new Error("Missing test server address");
  return { gateway, calls, coordinator, url: `ws://127.0.0.1:${address.port}/ws` };
}

const gateways: Array<Awaited<ReturnType<typeof startGateway>>> = [];
afterEach(async () => {
  for (const entry of gateways.splice(0)) await entry.gateway.close();
});

function connect(url: string, authorization = "Bearer valid", origin = "https://game.glika.example") {
  return new WebSocket(url, { headers: { authorization, origin } });
}

function nextJson(socket: WebSocket): Promise<Record<string, unknown>> {
  return new Promise((resolve, reject) => {
    const timeout = setTimeout(() => reject(new Error("Timed out waiting for WebSocket message")), 2_000);
    socket.once("message", (data) => {
      clearTimeout(timeout);
      resolve(JSON.parse(data.toString()) as Record<string, unknown>);
    });
    socket.once("error", (error) => {
      clearTimeout(timeout);
      reject(error);
    });
  });
}

describe("Durak WebSocket gateway", () => {
  it("authenticates, authorizes a room join and returns only the authenticated player's hand", async () => {
    const entry = await startGateway();
    gateways.push(entry);
    const socket = connect(entry.url);
    await once(socket, "open");

    socket.send(JSON.stringify({ type: "join", roomId: "room-1" }));
    const joined = await nextJson(socket);
    expect(joined.type).toBe("room.joined");
    expect((joined.view as PlayerView).you.id).toBe("user-1");
    expect((joined.view as PlayerView).you.hand[0]?.id).toBe("user-1-card");
    socket.close();
    await once(socket, "close");
  });

  it("uses the authenticated session identity instead of a spoofed playerId in action JSON", async () => {
    const entry = await startGateway();
    gateways.push(entry);
    const socket = connect(entry.url);
    await once(socket, "open");
    socket.send(JSON.stringify({ type: "join", roomId: "room-1" }));
    await nextJson(socket);
    socket.send(JSON.stringify({
      type: "action",
      roomId: "room-1",
      commandId: "command-1",
      expectedVersion: 3,
      playerId: "other",
      action: { type: "attack", cardId: "user-1-card" },
    }));
    await nextJson(socket);
    expect(entry.calls.some((call) => call.method === "submitAction" && call.args[0] === "user-1")).toBe(true);
    socket.close();
    await once(socket, "close");
  });

  it("issues rate-limited guest sessions and accepts their signed WebSocket identity", async () => {
    const secret = "test-guest-secret-that-is-long-enough-32";
    const entry = await startGateway(secret);
    gateways.push(entry);
    const address = entry.gateway.server.address();
    if (!address || typeof address === "string") throw new Error("Missing test server address");
    const issued = await fetch(`http://127.0.0.1:${address.port}/auth/guest`, {
      method: "POST",
      headers: { origin: "https://game.glika.example" },
    });
    expect(issued.status).toBe(201);
    const session = await issued.json() as { token: string; userId: string; expiresAt: number };
    expect(session.userId).toMatch(/^guest_[0-9a-f-]{36}$/i);
    const socket = new WebSocket(`${entry.url}?token=${encodeURIComponent(session.token)}`, {
      origin: "https://game.glika.example",
    });
    await once(socket, "open");
    socket.send(JSON.stringify({ type: "join", roomId: "room-1" }));
    const joined = await nextJson(socket);
    expect(joined.type).toBe("room.joined");
    expect((joined.view as PlayerView).you.id).toBe(session.userId);
    socket.close();
    await once(socket, "close");
  });

  it("limits guest session issuance to ten requests per minute per source", async () => {
    const entry = await startGateway("test-guest-secret-that-is-long-enough-32");
    gateways.push(entry);
    const address = entry.gateway.server.address();
    if (!address || typeof address === "string") throw new Error("Missing test server address");
    const url = `http://127.0.0.1:${address.port}/auth/guest`;
    const issue = () => fetch(url, {
      method: "POST",
      headers: { origin: "https://game.glika.example" },
    });
    const responses = [];
    for (let i = 0; i < 10; i += 1) responses.push(await issue());
    expect(responses.every((response) => response.status === 201)).toBe(true);
    expect((await issue()).status).toBe(429);
  });

  it("rejects guest session issuance from an unapproved origin", async () => {
    const entry = await startGateway("test-guest-secret-that-is-long-enough-32");
    gateways.push(entry);
    const address = entry.gateway.server.address();
    if (!address || typeof address === "string") throw new Error("Missing test server address");
    const response = await fetch(`http://127.0.0.1:${address.port}/auth/guest`, {
      method: "POST",
      headers: { origin: "https://attacker.example" },
    });
    expect(response.status).toBe(403);
  });

  it("rejects a WebSocket handshake without a valid authenticated session", async () => {
    const entry = await startGateway();
    gateways.push(entry);
    const socket = connect(entry.url, "Bearer invalid");
    const [, response] = await once(socket, "unexpected-response");
    expect((response as import("node:http").IncomingMessage).statusCode).toBe(401);
  });

  it("exposes a minimal health endpoint and no unauthenticated room data", async () => {
    const entry = await startGateway();
    gateways.push(entry);
    const address = entry.gateway.server.address();
    if (!address || typeof address === "string") throw new Error("Missing test server address");
    const health = await fetch(`http://127.0.0.1:${address.port}/health`);
    expect(health.status).toBe(200);
    expect(await health.json()).toEqual({ status: "ok", service: "glika-durak" });
    const room = await fetch(`http://127.0.0.1:${address.port}/rooms/room-1`);
    expect(room.status).toBe(404);
  });
});
