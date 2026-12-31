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
    createRoom: vi.fn(async (_roomId: string, _state: unknown) => ({ roomId: _roomId, version: 0, state: _state, updatedAt: 1 })),
    ensureRoom: vi.fn(async (_roomId: string, _state: unknown) => ({ roomId: _roomId, version: 0, state: _state, updatedAt: 1 })),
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
  Object.assign(coordinator, { onTimeoutCommitted: vi.fn(), setAbandonedCheck: vi.fn(), getGame: vi.fn(async () => null), nextGame: vi.fn(async () => true), removePlayer: vi.fn(async () => true) });
  return { coordinator: coordinator as unknown as DurakRoomCoordinator, calls };
}

async function startGateway(guestSessionSecret?: string, lobbyStore?: {
  createRoom: (input: { ownerUserId: string; capacity: number; codeHash?: string }) => Promise<unknown>;
  listPublicRooms: () => Promise<readonly unknown[]>;
  joinRoom: (userId: string, code: string) => Promise<unknown | null>;
}) {
  const { coordinator, calls } = makeCoordinator();
  const gateway = createDurakGateway({
    coordinator,
    authenticate: async (request) => request.headers.authorization === "Bearer valid"
      ? { userId: "user-1" }
      : request.headers.authorization === "Bearer outsider" ? { userId: "outsider" } : null,
    getRoomPolicy: async (roomId) => roomId === "room-1" ? policy : null,
    verifyPassword: () => false,
    allowedOrigins: ["https://game.glika.example"],
    ...(guestSessionSecret ? { guestSessionSecret } : {}),
    ...(lobbyStore ? { lobbyStore: lobbyStore as never } : {}),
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

  it("handles strict browser CORS preflight for guest auth and lobby APIs", async () => {
    const lobbyStore = {
      getCodeHash: vi.fn(async () => null),
      createRoom: vi.fn(async () => null),
      listPublicRooms: vi.fn(async () => []),
      joinRoom: vi.fn(async () => null),
    };
    const entry = await startGateway("test-guest-secret-that-is-long-enough-32", lobbyStore);
    gateways.push(entry);
    const address = entry.gateway.server.address();
    if (!address || typeof address === "string") throw new Error("Missing test server address");
    const base = `http://127.0.0.1:${address.port}`;

    const guestPreflight = await fetch(`${base}/auth/guest`, {
      method: "OPTIONS",
      headers: { origin: "https://game.glika.example", "access-control-request-method": "POST" },
    });
    expect(guestPreflight.status).toBe(204);
    expect(guestPreflight.headers.get("access-control-allow-origin")).toBe("https://game.glika.example");
    expect(guestPreflight.headers.get("access-control-allow-methods")).toContain("POST");

    const lobbyPreflight = await fetch(`${base}/lobby/rooms`, {
      method: "OPTIONS",
      headers: {
        origin: "https://game.glika.example",
        "access-control-request-method": "POST",
        "access-control-request-headers": "authorization,content-type",
      },
    });
    expect(lobbyPreflight.status).toBe(204);
    expect(lobbyPreflight.headers.get("access-control-allow-origin")).toBe("https://game.glika.example");
    expect(lobbyPreflight.headers.get("access-control-allow-headers")).toContain("authorization");

    const denied = await fetch(`${base}/lobby/rooms`, {
      method: "OPTIONS",
      headers: { origin: "https://attacker.example", "access-control-request-method": "POST" },
    });
    expect(denied.status).toBe(403);

    const guestResponse = await fetch(`${base}/auth/guest`, {
      method: "POST",
      headers: { origin: "https://game.glika.example" },
    });
    expect(guestResponse.status).toBe(201);
    expect(guestResponse.headers.get("access-control-allow-origin")).toBe("https://game.glika.example");

    const lobbyResponse = await fetch(`${base}/lobby/rooms`, {
      headers: { origin: "https://game.glika.example" },
    });
    expect(lobbyResponse.status).toBe(200);
    expect(lobbyResponse.headers.get("access-control-allow-origin")).toBe("https://game.glika.example");

    // Browsers may omit Origin on same-origin GET requests; public lobby reads remain available.
    const sameOriginList = await fetch(`${base}/lobby/rooms`);
    expect(sameOriginList.status).toBe(200);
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

  it("serves authenticated lobby create/list/join endpoints without trusting client user IDs", async () => {
    const calls: unknown[] = [];
    const lobbyStore = {
      getCodeHash: vi.fn(async () => null),
      createRoom: vi.fn(async (input: { ownerUserId: string; capacity: number }) => {
        calls.push(input);
        return {
          roomId: "room-created", ownerUserId: input.ownerUserId,
          capacity: input.capacity, playerCount: 1,
          status: "waiting", createdAt: 1, expiresAt: 999_999,
        };
      }),
      listPublicRooms: vi.fn(async () => [{
        roomId: "room-listed", ownerUserId: "hidden-owner",
        capacity: 4, playerCount: 1, status: "waiting",
        createdAt: 1, expiresAt: 999_999,
      }]),
      joinRoom: vi.fn(async (userId: string, code: string) => {
        calls.push({ userId, code });
        return {
          roomId: "room-listed", ownerUserId: "hidden-owner",
          capacity: 4, playerCount: 2, status: "waiting",
          createdAt: 1, expiresAt: 999_999,
        };
      }),
    };
    const entry = await startGateway(undefined, lobbyStore);
    gateways.push(entry);
    const address = entry.gateway.server.address();
    if (!address || typeof address === "string") throw new Error("Missing test server address");
    const base = `http://127.0.0.1:${address.port}`;
    const headers = { origin: "https://game.glika.example", authorization: "Bearer valid", "content-type": "application/json" };

    const created = await fetch(`${base}/lobby/rooms`, {
      method: "POST", headers,
      body: JSON.stringify({ capacity: 4, ownerUserId: "spoofed-user" }),
    });
    expect(created.status).toBe(201);
    expect(calls[0]).toEqual({ ownerUserId: "user-1", capacity: 4 });
    expect(await created.json()).toMatchObject({ room: { roomId: "room-created" } });

    const listed = await fetch(`${base}/lobby/rooms`, { headers: { origin: headers.origin } });
    expect(listed.status).toBe(200);
    const listBody = await listed.json() as { rooms: Array<Record<string, unknown>> };
    expect(listBody.rooms[0]).not.toHaveProperty("ownerUserId");

    const joined = await fetch(`${base}/lobby/join`, {
      method: "POST", headers, body: JSON.stringify({ roomId: "room-listed" }),
    });
    expect(joined.status).toBe(200);
    expect(calls[1]).toEqual({ userId: "user-1", code: "room-listed" });

    const unauthorized = await fetch(`${base}/lobby/rooms`, {
      method: "POST", headers: { origin: headers.origin, "content-type": "application/json" },
      body: JSON.stringify({ capacity: 2 }),
    });
    expect(unauthorized.status).toBe(401);
  });


  it("quick-joins the first available public table using the authenticated identity", async () => {
    const lobbyStore = {
      getCodeHash: vi.fn(async () => null),
      createRoom: vi.fn(async () => null),
      listPublicRooms: vi.fn(async () => [{
        roomId: "quick-room", ownerUserId: "table-owner",
        capacity: 4, playerCount: 1,
        status: "waiting" as const, createdAt: 1, expiresAt: 999_999,
      }]),
      joinRoom: vi.fn(async (userId: string, code: string) => ({
        roomId: "quick-room", ownerUserId: "table-owner",
        capacity: 4, playerCount: 2,
        status: "waiting" as const, createdAt: 1, expiresAt: 999_999,
      })),
      claimStart: vi.fn(async () => null),
      getStartingRoom: vi.fn(async () => null),
      markActive: vi.fn(async () => undefined),
      getRoomMembership: vi.fn(async () => false),
      getActiveRoomPolicy: vi.fn(async () => policy),
    };
    const entry = await startGateway(undefined, lobbyStore);
    gateways.push(entry);
    const address = entry.gateway.server.address();
    if (!address || typeof address === "string") throw new Error("Missing test server address");
    const response = await fetch(`http://127.0.0.1:${address.port}/lobby/quick-join`, {
      method: "POST",
      headers: { origin: "https://game.glika.example", authorization: "Bearer valid", "content-type": "application/json" },
      body: JSON.stringify({ userId: "spoofed-user" }),
    });
    expect(response.status).toBe(200);
    expect(await response.json()).toMatchObject({ room: { roomId: "quick-room", playerCount: 2 } });
    expect(lobbyStore.joinRoom).toHaveBeenCalledWith("user-1", "quick-room");
  });

  it("starts a full public table and permits only its seated player to join the WebSocket game", async () => {
    const lobbyStore = {
      getCodeHash: vi.fn(async () => null),
      createRoom: vi.fn(async () => null),
      listPublicRooms: vi.fn(async () => []),
      joinRoom: vi.fn(async (userId: string, code: string) => ({
        roomId: "full-room", ownerUserId: "owner",
        capacity: 2, playerCount: 2,
        status: "waiting" as const, createdAt: 1, expiresAt: 999_999,
      })),
      claimStart: vi.fn(async (roomId: string) => roomId === "full-room" ? ["user-1", "other"] : null),
      getStartingRoom: vi.fn(async () => null),
      markActive: vi.fn(async () => undefined),
      getRoomMembership: vi.fn(async (roomId: string, userId: string) =>
        roomId === "full-room" && userId === "user-1"),
      getActiveRoomPolicy: vi.fn(async () => policy),
    };
    const entry = await startGateway(undefined, lobbyStore);
    gateways.push(entry);
    const address = entry.gateway.server.address();
    if (!address || typeof address === "string") throw new Error("Missing test server address");
    const base = `http://127.0.0.1:${address.port}`;
    const headers = { origin: "https://game.glika.example", authorization: "Bearer valid", "content-type": "application/json" };
    const joined = await fetch(`${base}/lobby/join`, {
      method: "POST", headers, body: JSON.stringify({ roomId: "full-room" }),
    });
    expect(joined.status).toBe(200);
    expect(await joined.json()).toMatchObject({ room: { roomId: "full-room", status: "active" } });
    expect(lobbyStore.claimStart).toHaveBeenCalledWith("full-room");
    expect(lobbyStore.markActive).toHaveBeenCalledOnce();
    expect((entry.coordinator as unknown as { ensureRoom: ReturnType<typeof vi.fn> }).ensureRoom).toHaveBeenCalledOnce();

    const socket = connect(entry.url);
    await once(socket, "open");
    socket.send(JSON.stringify({ type: "join", roomId: "full-room" }));
    const message = await nextJson(socket);
    expect(message.type).toBe("room.joined");
    expect(lobbyStore.getActiveRoomPolicy).toHaveBeenCalledWith("full-room");
    socket.close();
    await once(socket, "close");

    const outsider = new WebSocket(entry.url, {
      headers: { authorization: "Bearer outsider", origin: "https://game.glika.example" },
    });
    await once(outsider, "open");
    outsider.send(JSON.stringify({ type: "join", roomId: "full-room" }));
    const denied = await nextJson(outsider);
    expect(denied).toEqual({ type: "error", code: "ROOM_MEMBERSHIP_REQUIRED" });
    outsider.close();
    await once(outsider, "close");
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

  it("seats a newcomer at a private table only with the right code, and stops guessing", async () => {
    let codeHash: string | null = null;
    const room = { roomId: "private-room", ownerUserId: "owner", capacity: 4, playerCount: 2, private: true,
      status: "waiting" as const, createdAt: 1, expiresAt: 999_999 };
    const lobbyStore = {
      createRoom: vi.fn(async (input: { codeHash?: string }) => { codeHash = input.codeHash ?? null; return room; }),
      listPublicRooms: vi.fn(async () => [room]),
      joinRoom: vi.fn(async () => room),
      getCodeHash: vi.fn(async () => codeHash),
      touchSeat: vi.fn(async () => null),
    };
    const entry = await startGateway(undefined, lobbyStore);
    gateways.push(entry);
    const address = entry.gateway.server.address();
    if (!address || typeof address === "string") throw new Error("Missing test server address");
    const post = (path: string, body: unknown) => fetch(`http://127.0.0.1:${address.port}${path}`, {
      method: "POST",
      headers: { origin: "https://game.glika.example", authorization: "Bearer valid", "content-type": "application/json" },
      body: JSON.stringify(body),
    });

    expect((await post("/lobby/rooms", { capacity: 4, code: "12ab" })).status).toBe(400);
    expect((await post("/lobby/rooms", { capacity: 4, code: "0427" })).status).toBe(201);
    expect(codeHash).toMatch(/^[0-9a-f]{64}$/);
    expect((await post("/lobby/quick-join", {})).status).toBe(404);
    expect((await post("/lobby/join", { roomId: "private-room" })).status).toBe(403);
    expect(lobbyStore.joinRoom).not.toHaveBeenCalled();
    expect((await post("/lobby/join", { roomId: "private-room", code: "0427" })).status).toBe(200);
    for (let i = 0; i < 9; i += 1) await post("/lobby/join", { roomId: "private-room", code: "9999" });
    expect((await post("/lobby/join", { roomId: "private-room", code: "0427" })).status).toBe(429);
  });
});
