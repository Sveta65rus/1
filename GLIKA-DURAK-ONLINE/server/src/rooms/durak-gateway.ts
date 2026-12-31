import { createHmac } from "node:crypto";
import { cleanName, PlayerNames } from "./player-names.js";
import { CHAT_PAUSE_MS, SMILEY_PRICE, VIP_PAUSE_MS, cleanChat, type ChatKind } from "./chat.js";
import { readVipPass, type SubscriptionCheck } from "./vip.js";
import { hashProfileKey, type PostgresProfileStore } from "./profile-store.js";
import { createServer, type IncomingMessage, type Server } from "node:http";
import { randomUUID } from "node:crypto";
import { WebSocket, WebSocketServer, type RawData } from "ws";
import { createGameState, type GameAction, type GameEvent } from "../game/engine/state.js";
import { createInitialDeal } from "../game/engine/deal.js";
import { createChineseGame, type ChineseOptions } from "../game/engine/chinese.js";
import {
  canJoinRoom,
  type PasswordVerifier,
  type RoomAccessPolicy,
  type VpnEntitlement,
} from "./access.js";
import type { DurakRoomCoordinator } from "./durak-room-coordinator.js";
import { authenticateGuestBearerRequest, authenticateGuestRequest, issueGuestSession } from "./guest-session.js";
import type { PostgresDurakLobbyStore, TableRules } from "./durak-lobby-store.js";

export interface AuthenticatedDurakPrincipal {
  /** Stable subject from a verified server-side session or access token. */
  readonly userId: string;
  /** Must be verified by the trusted authentication/VPN adapter. */
  readonly vpnEntitlement?: VpnEntitlement;
}

export interface DurakGatewayOptions {
  /** Remembered names and scores; without it everyone is an anonymous guest. */
  readonly profileStore?: Pick<PostgresProfileStore, "findUserId" | "get" | "save" | "remove" | "spend" | "usePass" | "linkSubscription" | "getSubscription">;
  /** GlikaVIP: the secret shared with the VPN cabinet and the way to ask whether a subscription is live. */
  readonly vip?: { readonly secret: string; readonly check: SubscriptionCheck };
  readonly coordinator: DurakRoomCoordinator;
  readonly authenticate: (request: IncomingMessage) => Promise<AuthenticatedDurakPrincipal | null>;
  readonly getRoomPolicy: (roomId: string) => Promise<RoomAccessPolicy | null>;
  readonly verifyPassword: PasswordVerifier;
  /** Exact browser origins allowed to open WebSocket connections. */
  readonly allowedOrigins: readonly string[];
  readonly now?: () => number;
  readonly maxMessagesPerWindow?: number;
  readonly messageWindowMs?: number;
  readonly createCommandId?: () => string;
  /** Enables public guest sessions. Keep the secret only in the server environment. */
  readonly guestSessionSecret?: string;
  /** How long a running table may stay without any connected player. */
  readonly abandonAfterMs?: number;
  readonly guestSessionTtlMs?: number;
  /** Optional PostgreSQL lobby API; absent in isolated gateway tests/hosts. */
  readonly lobbyStore?: PostgresDurakLobbyStore;
}

interface SocketSession {
  readonly principal: AuthenticatedDurakPrincipal;
  readonly rooms: Set<string>;
  windowStartedAt: number;
  messagesInWindow: number;
  lastChatAt?: number;
}

type ClientMessage =
  | { readonly type: "join"; readonly roomId: string; readonly name?: string; readonly numericCode?: string }
  | { readonly type: "action"; readonly roomId: string; readonly commandId: string; readonly expectedVersion: number; readonly action: GameAction }
  | { readonly type: "chat"; readonly roomId: string; readonly kind: ChatKind; readonly value: string }
  | { readonly type: "ping" };

function send(socket: WebSocket, payload: unknown): void {
  if (socket.readyState === WebSocket.OPEN) socket.send(JSON.stringify(payload));
}

function parseClientMessage(raw: string): ClientMessage | null {
  let value: unknown;
  try { value = JSON.parse(raw); } catch { return null; }
  if (!value || typeof value !== "object") return null;
  const message = value as Record<string, unknown>;
  if (message.type === "ping") return { type: "ping" };
  if (message.type === "join") {
    if (typeof message.roomId !== "string" || message.roomId.length < 1 || message.roomId.length > 80) return null;
    if (message.numericCode !== undefined && typeof message.numericCode !== "string") return null;
    return {
      type: "join",
      roomId: message.roomId,
      ...(typeof message.name === "string" ? { name: message.name } : {}),
      ...(typeof message.numericCode === "string" ? { numericCode: message.numericCode } : {}),
    };
  }
  if (message.type === "chat") {
    if (typeof message.roomId !== "string" || message.roomId.length < 1 || message.roomId.length > 80) return null;
    const chat = cleanChat(message.kind, message.value);
    return chat ? { type: "chat", roomId: message.roomId, ...chat } : null;
  }
  if (message.type === "action") {
    if (
      typeof message.roomId !== "string" || message.roomId.length < 1 || message.roomId.length > 80
      || typeof message.commandId !== "string" || message.commandId.length < 1 || message.commandId.length > 128
      || !Number.isSafeInteger(message.expectedVersion) || (message.expectedVersion as number) < 0
      || !isGameAction(message.action)
    ) return null;
    return {
      type: "action",
      roomId: message.roomId,
      commandId: message.commandId,
      expectedVersion: message.expectedVersion as number,
      action: message.action,
    };
  }
  return null;
}

function isGameAction(value: unknown): value is GameAction {
  if (!value || typeof value !== "object") return false;
  const action = value as Record<string, unknown>;
  switch (action.type) {
    case "attack":
    case "throw-in":
    case "transfer":
      return typeof action.cardId === "string" && action.cardId.length > 0 && action.cardId.length <= 80;
    case "defend":
      return typeof action.cardId === "string" && action.cardId.length > 0
        && Number.isSafeInteger(action.pairIndex) && (action.pairIndex as number) >= 0;
    case "play":
    case "under":
      return Array.isArray(action.cardIds) && action.cardIds.length >= 1 && action.cardIds.length <= 9
        && action.cardIds.every((id) => typeof id === "string" && id.length > 0 && id.length <= 80);
    case "blind":
      return Number.isSafeInteger(action.index) && (action.index as number) >= 0 && (action.index as number) <= 2;
    case "take":
    case "finish-attack":
      return Object.keys(action).every((key) => key === "type");
    default:
      return false;
  }
}

/** Strip private drawn card identities before broadcasting events to a whole room. */
function publicEvents(events: readonly GameEvent[]): readonly unknown[] {
  return events.map((event) => event.type === "cards-drawn"
    ? { type: event.type, playerId: event.playerId, count: event.cards.length }
    : event);
}

async function readJsonBody(request: IncomingMessage, maxBytes = 8 * 1024): Promise<Record<string, unknown> | null> {
  const chunks: Buffer[] = [];
  let size = 0;
  for await (const chunk of request) {
    const buffer = Buffer.isBuffer(chunk) ? chunk : Buffer.from(chunk);
    size += buffer.length;
    if (size > maxBytes) return null;
    chunks.push(buffer);
  }
  try {
    const parsed: unknown = JSON.parse(Buffer.concat(chunks).toString("utf8"));
    return parsed && typeof parsed === "object" && !Array.isArray(parsed)
      ? parsed as Record<string, unknown> : null;
  } catch {
    return null;
  }
}

const ORDINARY_TABLE = { vip: false, mode: "throw-in", secondTrump: false } as const;

/** Deal a fresh game according to the table's rules. */
function dealTable(playerIds: readonly string[], rules: TableRules) {
  if (rules.mode === "chinese") return createChineseGame(playerIds, rules.chinese ?? { packs: 1, single: false, fast: false });
  return createGameState(createInitialDeal(playerIds, undefined, { secondTrump: rules.secondTrump }), {
    mode: rules.mode, attackerId: playerIds[0]!, defenderId: playerIds[1]!, allowOtherPlayersThrowIn: true,
    lastChance: true,
  });
}

/** Options of a Chinese table as sent by the client; anything odd falls back to the default. */
function chineseOptions(value: unknown): ChineseOptions {
  const body = (value ?? {}) as Record<string, unknown>;
  const packs = body.packs === 0 || body.packs === 2 ? body.packs : 1;
  return { packs, single: packs > 0 && body.single === true, fast: body.fast === true };
}

async function ensureLobbyGame(
  roomId: string,
  playerIds: readonly string[],
  lobbyStore: PostgresDurakLobbyStore,
  coordinator: DurakRoomCoordinator,
): Promise<void> {
  if (playerIds.length < 2) throw new Error("A Durak lobby needs at least two players");
  const rules = await lobbyStore.getTableRules?.(roomId) ?? ORDINARY_TABLE;
  const state = dealTable(playerIds, rules);
  await coordinator.ensureRoom(roomId, state);
  await lobbyStore.markActive(roomId);
}

/** Resume a room claimed by a process that crashed before marking it active. */
export async function recoverStartingLobbyRooms(
  lobbyStore: PostgresDurakLobbyStore,
  coordinator: DurakRoomCoordinator,
): Promise<number> {
  const starting = await lobbyStore.listStartingRooms();
  let recovered = 0;
  for (const room of starting) {
    await ensureLobbyGame(room.roomId, room.playerIds, lobbyStore, coordinator);
    recovered += 1;
  }
  return recovered;
}

async function startFullLobbyRoom(roomId: string, lobbyStore: PostgresDurakLobbyStore, coordinator: DurakRoomCoordinator): Promise<boolean> {
  const claimed = await lobbyStore.claimStart(roomId);
  if (claimed) {
    await ensureLobbyGame(roomId, claimed, lobbyStore, coordinator);
    return true;
  }
  const interrupted = await lobbyStore.getStartingRoom(roomId);
  if (!interrupted || interrupted.status !== "starting") return false;
  await ensureLobbyGame(roomId, interrupted.playerIds, lobbyStore, coordinator);
  return true;
}

function writeHttp(response: import("node:http").ServerResponse, status: number, body: unknown, corsOrigin?: string): void {
  response.writeHead(status, {
    "content-type": "application/json; charset=utf-8",
    "cache-control": "no-store",
    "x-content-type-options": "nosniff",
    ...(corsOrigin ? { "access-control-allow-origin": corsOrigin, vary: "Origin" } : {}),
  });
  response.end(JSON.stringify(body));
}

/**
 * Authenticated WebSocket gateway. The host injects its real session/JWT
 * verifier and room-policy lookup; browser-supplied user IDs are never trusted.
 * This module intentionally does not invent a GLIKA VPN API or token format.
 */
export function createDurakGateway(options: DurakGatewayOptions): {
  readonly server: Server;
  readonly webSockets: WebSocketServer;
  close(): Promise<void>;
} {
  if (options.allowedOrigins.length === 0) {
    throw new Error("At least one explicit WebSocket browser origin must be configured");
  }
  const now = options.now ?? Date.now;
  const createCommandId = options.createCommandId ?? randomUUID;
  const maxMessages = options.maxMessagesPerWindow ?? 60;
  const windowMs = options.messageWindowMs ?? 10_000;
  if (!Number.isSafeInteger(maxMessages) || maxMessages < 1 || !Number.isSafeInteger(windowMs) || windowMs < 1_000) {
    throw new RangeError("Invalid WebSocket message rate limit");
  }

  const sessions = new WeakMap<WebSocket, SocketSession>();
  const names = new PlayerNames();
  const hashCode = (code: string) => createHmac("sha256", options.guestSessionSecret ?? "durak-table-code").update(code).digest("hex");
  // Четыре цифры перебираются быстро, поэтому ошибки считаются на стол, а не на гостя.
  const wrongCodes = new Map<string, { startedAt: number; count: number }>();
  const roomSockets = new Map<string, Set<WebSocket>>();
  const vipCache = new Map<string, { until: number; checkedAt: number }>();
  /** Live subscription, re-asked every five minutes. A failed check keeps the last answer. */
  const isVip = async (userId: string): Promise<boolean> => {
    if (!options.vip || !options.profileStore) return false;
    const subject = await options.profileStore.getSubscription(userId);
    if (!subject) return false;
    const time = now();
    let entry = vipCache.get(subject);
    if (!entry || time - entry.checkedAt >= 300_000) {
      try {
        entry = { until: await options.vip.check(subject), checkedAt: time };
        if (vipCache.size >= 10_000) vipCache.clear();
        vipCache.set(subject, entry);
      } catch { if (!entry) return false; }
    }
    return entry.until > time;
  };

  const guestIssueWindows = new Map<string, { startedAt: number; count: number }>();
  const lobbyApiWindows = new Map<string, { startedAt: number; count: number }>();
  const server = createServer((request, response) => {
    void (async () => {
    const url = new URL(request.url ?? "/", "http://localhost");
    if (request.method === "GET" && url.pathname === "/health") {
      writeHttp(response, 200, { status: "ok", service: "glika-durak" });
      return;
    }
    if (url.pathname.startsWith("/lobby/")) {
      const origin = request.headers.origin;
      if ((origin && !options.allowedOrigins.includes(origin)) || (!origin && request.method !== "GET")) {
        writeHttp(response, 403, { error: "ORIGIN_NOT_ALLOWED" });
        return;
      }
      const respond = (status: number, body: unknown) => writeHttp(response, status, body, origin);
      if (request.method === "OPTIONS") {
        response.writeHead(204, {
          "access-control-allow-origin": origin,
          "access-control-allow-methods": "GET, POST, OPTIONS",
          "access-control-allow-headers": "authorization, content-type",
          "access-control-max-age": "600",
          vary: "Origin",
        });
        response.end();
        return;
      }
      if (!options.lobbyStore) {
        respond(503, { error: "LOBBY_UNAVAILABLE" });
        return;
      }
      const currentTime = now();
      // Behind a reverse proxy every visitor shares one address, so signed guests get their own bucket.
      const signedGuest = options.guestSessionSecret
        ? authenticateGuestBearerRequest(request, options.guestSessionSecret, currentTime)
        : null;
      const address = signedGuest?.userId ?? request.socket.remoteAddress ?? "unknown";
      for (const [key, bucket] of lobbyApiWindows) {
        if (currentTime - bucket.startedAt >= 60_000) lobbyApiWindows.delete(key);
      }
      let rate = lobbyApiWindows.get(address);
      if (!rate) {
        if (lobbyApiWindows.size >= 4096) {
          respond( 429, { error: "RATE_LIMITED" });
          return;
        }
        rate = { startedAt: currentTime, count: 0 };
        lobbyApiWindows.set(address, rate);
      }
      rate.count += 1;
      if (rate.count > 60) {
        respond( 429, { error: "RATE_LIMITED" });
        return;
      }

      if (request.method === "GET" && url.pathname === "/lobby/rooms") {
        const all = await options.lobbyStore.listPublicRooms();
        // VIP tables are listed only for subscribers
        const vip = signedGuest ? await isVip(signedGuest.userId) : false;
        const rooms = all.filter((room) => vip || !room.vip);
        respond( 200, { rooms: rooms.map(({ ownerUserId, ...room }) => ({ ...room, ownerName: names.get(ownerUserId) })) });
        return;
      }

      const guest = options.guestSessionSecret
        ? authenticateGuestBearerRequest(request, options.guestSessionSecret, currentTime)
        : null;
      const principal = guest ?? await options.authenticate(request);
      if (!principal?.userId || principal.userId.length > 128) {
        respond( 401, { error: "AUTH_REQUIRED" });
        return;
      }

      if (request.method === "POST" && (url.pathname === "/lobby/profile" || url.pathname === "/lobby/profile/delete")) {
        const profiles = options.profileStore;
        if (!profiles) {
          respond( 503, { error: "PROFILES_UNAVAILABLE" });
          return;
        }
        if (url.pathname === "/lobby/profile/delete") {
          await profiles.remove(principal.userId);
          names.set(principal.userId, "");
          respond( 200, { profile: null });
          return;
        }
        const body = await readJsonBody(request);
        const name = cleanName(body?.name);
        if (name) names.set(principal.userId, name);
        const saved = await profiles.save(principal.userId, name);
        respond( 200, { profile: { ...saved, vip: await isVip(principal.userId) } });
        return;
      }

      if (request.method === "POST" && url.pathname === "/lobby/vip") {
        const profiles = options.profileStore;
        const pass = options.vip ? readVipPass((await readJsonBody(request))?.pass, options.vip.secret, currentTime) : null;
        if (!profiles || !pass) {
          respond( 403, { error: "PASS_INVALID" });
          return;
        }
        if (!await profiles.usePass(pass.nonce, pass.expiresAt)) {
          respond( 403, { error: "PASS_USED" });
          return;
        }
        await profiles.save(principal.userId, "");
        await profiles.linkSubscription(principal.userId, pass.subject);
        vipCache.delete(pass.subject);
        respond( 200, { vip: await isVip(principal.userId) });
        return;
      }

      if (request.method === "POST" && url.pathname === "/lobby/rooms") {
        const body = await readJsonBody(request);
        if (!body || !Number.isInteger(body.capacity) || (body.capacity as number) < 2 || (body.capacity as number) > 6) {
          respond( 400, { error: "INVALID_ROOM_REQUEST" });
          return;
        }
        if (body.code !== undefined && !(typeof body.code === "string" && /^\d{4}$/.test(body.code))) {
          respond( 400, { error: "INVALID_CODE" });
          return;
        }
        const vip = body.vip === true;
        if (vip && !await isVip(principal.userId)) {
          respond( 403, { error: "VIP_REQUIRED" });
          return;
        }
        const mode = body.mode === "transfer" ? "transfer" as const : body.mode === "chinese" ? "chinese" as const : "throw-in" as const;
        // 36 cards are enough for four at most, whatever the number of face-down triples
        if (vip && mode === "chinese" && (body.capacity as number) > 4) {
          respond( 400, { error: "INVALID_ROOM_REQUEST" });
          return;
        }
        const room = await options.lobbyStore.createRoom({
          ...(vip ? { vip, mode, secondTrump: mode !== "chinese" && body.secondTrump === true } : {}),
          ...(vip && mode === "chinese" ? { chinese: chineseOptions(body.chinese) } : {}),
          ownerUserId: principal.userId,
          capacity: body.capacity as number,
          ...(typeof body.code === "string" ? { codeHash: hashCode(body.code) } : {}),
        });
        names.set(principal.userId, body.name);
        const { ownerUserId: _owner, ...publicRoom } = room;
        respond( 201, { room: publicRoom });
        return;
      }

      if (request.method === "POST" && ["/lobby/enter", "/lobby/leave", "/lobby/start", "/lobby/join"].includes(url.pathname)) {
        const body = await readJsonBody(request);
        if (!body || typeof body.roomId !== "string" || body.roomId.length > 80) {
          respond( 400, { error: "INVALID_ROOM_ID" });
          return;
        }
        const roomId = body.roomId;
        names.set(principal.userId, body.name);
        const lobby = options.lobbyStore;
        if (url.pathname === "/lobby/enter") {
          const seated = await lobby.getRoomMembership(roomId, principal.userId) === true;
          const seat = await lobby.touchSeat(roomId, principal.userId);
          if (!seat) {
            respond( 404, { error: "ROOM_CLOSED" });
            return;
          }
          const game = seated ? await options.coordinator.getGame(roomId) : null;
          const playing = game?.playerIds.includes(principal.userId) ?? false;
          // waiting — партия не начата; active — я играю; queued — жду конца чужой; over — можно начинать новую
          const status = !game ? "waiting" : game.over ? "over" : playing ? "active" : "queued";
          const rules = await lobby.getTableRules?.(roomId) ?? ORDINARY_TABLE;
          respond( 200, { roomId, status, playing, ...rules, ...seat });
          return;
        }
        if (url.pathname === "/lobby/leave") {
          if (await lobby.getRoomMembership(roomId, principal.userId) === true) {
            // сначала отключаем его окна, чтобы им не слали чужой стол
            for (const socket of [...(roomSockets.get(roomId) ?? [])]) {
              if (sessions.get(socket)?.principal.userId !== principal.userId) continue;
              sessions.get(socket)!.rooms.delete(roomId);
              removeFromRoom(socket, roomId);
              send(socket, { type: "error", code: "ROOM_NOT_FOUND" });
            }
            if (!await options.coordinator.removePlayer(roomId, principal.userId, createCommandId())) {
              respond( 409, { error: "REQUEST_FAILED" });
              return;
            }
            await lobby.leaveRoom(principal.userId, roomId);
            await broadcastSnapshots(roomId);
          } else {
            await lobby.leaveRoom(principal.userId, roomId);
          }
          respond( 200, { roomId });
          return;
        }
        if (url.pathname === "/lobby/start") {
          if (!await lobby.touchSeat(roomId, principal.userId)) {
            respond( 403, { error: "ROOM_NOT_ACTIVE_OR_NOT_MEMBER" });
            return;
          }
          if (await lobby.getRoomMembership(roomId, principal.userId) === true) {
            if (!await startNextGame(roomId)) {
              respond( 409, { error: "NOT_ENOUGH_PLAYERS" });
              return;
            }
          } else {
            const claimed = await lobby.claimStart(roomId, 2);
            if (!claimed) {
              respond( 409, { error: "NOT_ENOUGH_PLAYERS" });
              return;
            }
            await ensureLobbyGame(roomId, claimed, lobby, options.coordinator);
          }
          respond( 200, { roomId, status: "active" });
          return;
        }
        if ((await lobby.getTableRules?.(roomId))?.vip && !await isVip(principal.userId)) {
          respond( 403, { error: "VIP_REQUIRED" });
          return;
        }
        const codeHash = await lobby.getCodeHash(roomId);
        // сидящего за столом повторно не спрашиваем
        if (codeHash && !await lobby.touchSeat(roomId, principal.userId)) {
          const time = now();
          for (const [key, entry] of wrongCodes) if (time - entry.startedAt >= 600_000) wrongCodes.delete(key);
          const attempts = wrongCodes.get(roomId) ?? { startedAt: time, count: 0 };
          if (attempts.count >= 10) {
            respond( 429, { error: "TOO_MANY_CODES" });
            return;
          }
          if (typeof body.code !== "string" || hashCode(body.code) !== codeHash) {
            attempts.count += 1;
            wrongCodes.set(roomId, attempts);
            respond( 403, { error: "WRONG_CODE" });
            return;
          }
        }
        const room = await lobby.joinRoom(principal.userId, roomId);
        if (!room) {
          respond( 404, { error: "ROOM_NOT_FOUND_OR_FULL" });
          return;
        }
        const started = room.status === "waiting" && room.playerCount === room.capacity
          && await startFullLobbyRoom(room.roomId, lobby, options.coordinator);
        const { ownerUserId: _owner, ...publicRoom } = room;
        respond( 200, { room: { ...publicRoom, status: started ? "active" : room.status } });
        return;
      }

      if (request.method === "POST" && url.pathname === "/lobby/quick-join") {
        names.set(principal.userId, (await readJsonBody(request))?.name);
        const rooms = [...await options.lobbyStore.listPublicRooms(100)]
          .sort((a, b) => Number(a.status !== "waiting") - Number(b.status !== "waiting"));
        for (const candidate of rooms) {
          if (candidate.ownerUserId === principal.userId || candidate.private || candidate.vip) continue;
          const room = await options.lobbyStore.joinRoom(principal.userId, candidate.roomId);
          if (!room) continue;
          const started = room.status === "waiting" && room.playerCount === room.capacity
            && await startFullLobbyRoom(room.roomId, options.lobbyStore, options.coordinator);
          const { ownerUserId: _owner, ...publicRoom } = room;
          respond( 200, { room: { ...publicRoom, status: started ? "active" : room.status } });
          return;
        }
        respond( 404, { error: "NO_OPEN_TABLES" });
        return;
      }

      respond( 404, { error: "NOT_FOUND" });
      return;
    }
    if ((request.method === "POST" || request.method === "OPTIONS") && url.pathname === "/auth/guest" && options.guestSessionSecret) {
      const origin = request.headers.origin;
      if (!origin || !options.allowedOrigins.includes(origin)) {
        writeHttp(response, 403, { error: "ORIGIN_NOT_ALLOWED" });
        return;
      }
      if (request.method === "OPTIONS") {
        response.writeHead(204, {
          "access-control-allow-origin": origin,
          "access-control-allow-methods": "POST, OPTIONS",
          "access-control-allow-headers": "content-type, authorization",
          "access-control-max-age": "600",
          vary: "Origin",
        });
        response.end();
        return;
      }
      const respond = (status: number, body: unknown) => writeHttp(response, status, body, origin);
      // A saved key brings the same player back after the short token has expired, or on another device.
      const body = await readJsonBody(request).catch(() => null);
      const keyHash = options.profileStore ? hashProfileKey(body?.profileKey) : null;
      const remembered = keyHash ? await options.profileStore!.findUserId(keyHash) : null;
      const address = request.socket.remoteAddress ?? "unknown";
      const currentTime = now();
      // Expire old buckets before allocating a new one. Keep the map bounded:
      // do not insert an entry and then leave the map permanently over capacity.
      for (const [key, bucket] of guestIssueWindows) {
        if (currentTime - bucket.startedAt >= 60_000) guestIssueWindows.delete(key);
      }
      let window = guestIssueWindows.get(address);
      if (!window) {
        if (guestIssueWindows.size >= 4096) {
          respond( 429, { error: "RATE_LIMITED" });
          return;
        }
        window = { startedAt: currentTime, count: 0 };
        guestIssueWindows.set(address, window);
      }
      const returning = authenticateGuestBearerRequest(request, options.guestSessionSecret, currentTime);
      const known = remembered ?? returning?.userId;
      if (!known) window.count += 1;
      if (!known && window.count > 10) {
        respond( 429, { error: "RATE_LIMITED" });
        return;
      }
      if (body?.profileKey !== undefined && !remembered) {
        respond( 404, { error: "PROFILE_NOT_FOUND" });
        return;
      }
      try {
        const session = issueGuestSession(options.guestSessionSecret, {
          now: currentTime,
          ...(known ? { userId: known } : {}),
          ...(options.guestSessionTtlMs ? { ttlMs: options.guestSessionTtlMs } : {}),
        });
        respond( 201, {
          token: session.token,
          userId: session.userId,
          expiresAt: session.expiresAt,
        });
      } catch {
        respond( 503, { error: "GUEST_AUTH_UNAVAILABLE" });
      }
      return;
    }
    writeHttp(response, 404, { error: "NOT_FOUND" });
    })().catch(() => {
      if (!response.headersSent) writeHttp(response, 500, { error: "REQUEST_FAILED" });
      else response.destroy();
    });
  });
  const webSockets = new WebSocketServer({ noServer: true, maxPayload: 16 * 1024, perMessageDeflate: false });

  const removeFromRoom = (socket: WebSocket, roomId: string): void => {
    const sockets = roomSockets.get(roomId);
    if (!sockets) return;
    sockets.delete(socket);
    if (sockets.size === 0) roomSockets.delete(roomId);
  };

  const broadcastSnapshots = async (roomId: string, events: readonly GameEvent[] = []): Promise<void> => {
    const sockets = [...(roomSockets.get(roomId) ?? [])];
    await Promise.all(sockets.map(async (socket) => {
      const session = sessions.get(socket);
      if (!session || socket.readyState !== WebSocket.OPEN) return;
      try {
        const snapshot = await options.coordinator.getPlayerSnapshot(roomId, session.principal.userId);
        if (!snapshot) return;
        send(socket, {
          type: "room.state",
          roomId,
          version: snapshot.room.version,
          view: names.decorate(snapshot.view),
          events: publicEvents(events),
          deadline: snapshot.deadline ? {
            playerId: snapshot.deadline.playerId,
            deadlineAt: snapshot.deadline.deadlineAt,
          } : null,
        });
      } catch {
        send(socket, { type: "error", code: "ROOM_ACCESS_DENIED" });
        socket.close(1008, "Room access denied");
      }
    }));
  };

  // Tables with nobody connected are closed after a grace period that covers reloads and restarts.
  const emptySince = new Map<string, number>();
  options.coordinator.setAbandonedCheck(async (roomId) => {
    if (roomSockets.get(roomId)?.size) {
      emptySince.delete(roomId);
      return false;
    }
    const since = emptySince.get(roomId) ?? now();
    emptySince.set(roomId, since);
    if (now() - since < (options.abandonAfterMs ?? 120_000)) return false;
    emptySince.delete(roomId);
    await options.lobbyStore?.finishRoom(roomId);
    return true;
  });

  /** Deal again once a game is over, including those who sat down while it was running. */
  const startNextGame = async (roomId: string): Promise<boolean> => {
    const game = await options.coordinator.getGame(roomId);
    if (!game) return false;
    if (!game.over) return true;
    const players = await options.lobbyStore!.keepPresentPlayers(roomId);
    if (players.length < 2) return false;
    for (const socket of [...(roomSockets.get(roomId) ?? [])]) {
      if (players.includes(sessions.get(socket)!.principal.userId)) continue;
      sessions.get(socket)!.rooms.delete(roomId);
      removeFromRoom(socket, roomId);
      send(socket, { type: "error", code: "ROOM_NOT_FOUND" });
    }
    const rules = await options.lobbyStore!.getTableRules?.(roomId) ?? ORDINARY_TABLE;
    const state = dealTable(players, rules);
    if (!await options.coordinator.nextGame(roomId, state, createCommandId())) return false;
    await broadcastSnapshots(roomId);
    return true;
  };

  options.coordinator.onTimeoutCommitted((roomId, events) => {
    void broadcastSnapshots(roomId, events);
  });

  const hasOpenSocket = (roomId: string, userId: string): boolean =>
    [...(roomSockets.get(roomId) ?? [])].some((socket) => sessions.get(socket)?.principal.userId === userId);

  /** Presence is a versioned transition: retry lost races, then resync everyone else. */
  const markDisconnected = async (roomId: string, userId: string): Promise<void> => {
    for (let attempt = 0; attempt < 5; attempt += 1) {
      // The player may have come back while we were retrying.
      if (hasOpenSocket(roomId, userId)) return;
      const result = await options.coordinator.setPlayerConnected(roomId, userId, false, createCommandId());
      if (result.status !== "version-conflict") {
        await broadcastSnapshots(roomId);
        return;
      }
    }
  };

  const handleJoin = async (
    socket: WebSocket,
    session: SocketSession,
    message: Extract<ClientMessage, { type: "join" }>,
  ): Promise<void> => {
    const lobbyMembership = options.lobbyStore
      ? await options.lobbyStore.getRoomMembership(message.roomId, session.principal.userId)
      : null;
    if (lobbyMembership === false) {
      send(socket, { type: "error", code: "ROOM_MEMBERSHIP_REQUIRED" });
      return;
    }
    const policy = lobbyMembership === true
      ? await options.lobbyStore!.getActiveRoomPolicy(message.roomId)
      : await options.getRoomPolicy(message.roomId);
    if (!policy) {
      send(socket, { type: "error", code: "ROOM_NOT_FOUND" });
      return;
    }
    const decision = canJoinRoom(policy, {
      userId: session.principal.userId,
      now: now(),
      ...(message.numericCode ? { numericCode: message.numericCode } : {}),
      ...(session.principal.vpnEntitlement ? { vpnEntitlement: session.principal.vpnEntitlement } : {}),
    }, options.verifyPassword);
    if (!decision.allowed) {
      send(socket, { type: "error", code: decision.reason });
      return;
    }

    names.set(session.principal.userId, message.name);
    const reconnect = await options.coordinator.reconnect(
      message.roomId,
      session.principal.userId,
      createCommandId(),
    );
    if (reconnect.status === "version-conflict" || !reconnect.view) {
      send(socket, { type: "error", code: "ROOM_MEMBERSHIP_REQUIRED" });
      return;
    }

    // The socket may have closed while the join was being committed.
    if (socket.readyState !== WebSocket.OPEN) {
      await markDisconnected(message.roomId, session.principal.userId);
      return;
    }

    session.rooms.add(message.roomId);
    const sockets = roomSockets.get(message.roomId) ?? new Set<WebSocket>();
    sockets.add(socket);
    emptySince.delete(message.roomId);
    roomSockets.set(message.roomId, sockets);
    send(socket, {
      type: "room.joined",
      roomId: message.roomId,
      version: reconnect.roomVersion,
      view: names.decorate(reconnect.view),
      deadline: reconnect.deadline ? {
        playerId: reconnect.deadline.playerId,
        deadlineAt: reconnect.deadline.deadlineAt,
      } : null,
    });
    await broadcastSnapshots(message.roomId);
  };

  const handleAction = async (
    socket: WebSocket,
    session: SocketSession,
    message: Extract<ClientMessage, { type: "action" }>,
  ): Promise<void> => {
    if (!session.rooms.has(message.roomId)) {
      send(socket, { type: "error", code: "JOIN_REQUIRED" });
      return;
    }
    const result = await options.coordinator.submitAction({
      roomId: message.roomId,
      playerId: session.principal.userId,
      commandId: message.commandId,
      expectedVersion: message.expectedVersion,
      action: message.action,
    });
    if (result.status === "not-found") {
      send(socket, { type: "error", code: "ROOM_NOT_FOUND" });
      return;
    }
    if (result.status === "version-conflict") {
      send(socket, {
        type: "room.conflict",
        roomId: message.roomId,
        version: result.roomVersion,
        view: result.view && names.decorate(result.view),
      });
      return;
    }
    await broadcastSnapshots(message.roomId, result.events);
  };

  server.on("upgrade", (request, socket, head) => {
    const url = new URL(request.url ?? "/", "http://localhost");
    if (url.pathname !== "/ws") {
      socket.write("HTTP/1.1 404 Not Found\r\nConnection: close\r\n\r\n");
      socket.destroy();
      return;
    }
    const origin = request.headers.origin;
    if (origin && !options.allowedOrigins.includes(origin)) {
      socket.write("HTTP/1.1 403 Forbidden\r\nConnection: close\r\n\r\n");
      socket.destroy();
      return;
    }
    const principalPromise = options.guestSessionSecret
      ? Promise.resolve(authenticateGuestRequest(request, options.guestSessionSecret, now()))
          .then((guest) => guest ?? options.authenticate(request))
      : options.authenticate(request);
    void principalPromise.then((principal) => {
      if (!principal?.userId || principal.userId.length > 128) {
        socket.write("HTTP/1.1 401 Unauthorized\r\nConnection: close\r\n\r\n");
        socket.destroy();
        return;
      }
      webSockets.handleUpgrade(request, socket, head, (webSocket) => {
        sessions.set(webSocket, {
          principal,
          rooms: new Set(),
          windowStartedAt: now(),
          messagesInWindow: 0,
        });
        webSockets.emit("connection", webSocket, request);
      });
    }).catch(() => {
      socket.write("HTTP/1.1 401 Unauthorized\r\nConnection: close\r\n\r\n");
      socket.destroy();
    });
  });

  /** Smileys between the players of one table; nothing is stored. */
  const handleChat = async (
    socket: WebSocket,
    session: SocketSession,
    message: Extract<ClientMessage, { type: "chat" }>,
  ): Promise<void> => {
    const refuse = (code: string) => send(socket, { type: "error", code });
    if (!session.rooms.has(message.roomId)) return refuse("ROOM_MEMBERSHIP_REQUIRED");
    const vipTable = (await options.lobbyStore?.getTableRules?.(message.roomId))?.vip ?? false;
    if (message.kind === "text" && !vipTable) return refuse("CHAT_VIP_ONLY");
    const time = now();
    const pause = vipTable ? VIP_PAUSE_MS : CHAT_PAUSE_MS;
    if (session.lastChatAt !== undefined && time - session.lastChatAt < pause) return refuse("CHAT_TOO_FAST");
    session.lastChatAt = time;
    const userId = session.principal.userId;
    if (!vipTable && options.profileStore) {
      const left = await options.profileStore.spend(userId, SMILEY_PRICE);
      if (left === null) return refuse("NOT_ENOUGH_BUTTERFLIES");
      send(socket, { type: "wallet", butterflies: left });
    }
    for (const other of roomSockets.get(message.roomId) ?? []) {
      send(other, { type: "chat", roomId: message.roomId, from: userId, kind: message.kind, value: message.value });
    }
  };

  webSockets.on("connection", (socket: WebSocket, _request: IncomingMessage) => {
    const session = sessions.get(socket);
    if (!session) {
      socket.close(1011, "Missing authenticated session");
      return;
    }

    socket.on("message", (data: RawData, isBinary: boolean) => {
      if (isBinary) {
        send(socket, { type: "error", code: "TEXT_MESSAGES_ONLY" });
        socket.close(1003, "Text messages only");
        return;
      }
      const currentTime = now();
      if (currentTime - session.windowStartedAt >= windowMs) {
        session.windowStartedAt = currentTime;
        session.messagesInWindow = 0;
      }
      session.messagesInWindow += 1;
      if (session.messagesInWindow > maxMessages) {
        send(socket, { type: "error", code: "RATE_LIMITED" });
        socket.close(1008, "Rate limit exceeded");
        return;
      }

      const message = parseClientMessage(data.toString());
      if (!message) {
        send(socket, { type: "error", code: "INVALID_MESSAGE" });
        return;
      }
      if (message.type === "ping") {
        send(socket, { type: "pong", at: currentTime });
        return;
      }
      const task = message.type === "chat"
        ? handleChat(socket, session, message)
        : message.type === "join"
        ? handleJoin(socket, session, message)
        : handleAction(socket, session, message);
      void task.catch(() => send(socket, { type: "error", code: "REQUEST_FAILED" }));
    });

    socket.on("close", () => {
      for (const roomId of session.rooms) {
        removeFromRoom(socket, roomId);
        void markDisconnected(roomId, session.principal.userId).catch(() => undefined);
      }
    });
  });

  return {
    server,
    webSockets,
    close: async () => {
      for (const socket of webSockets.clients) socket.close(1001, "Server shutting down");
      await new Promise<void>((resolve, reject) => {
        webSockets.close((error) => error ? reject(error) : resolve());
      });
      await new Promise<void>((resolve, reject) => {
        if (!server.listening) return resolve();
        server.close((error) => error ? reject(error) : resolve());
      });
    },
  };
}
