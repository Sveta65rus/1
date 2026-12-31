/* Имя игрока уходит с каждым запросом: сервер хранит его только в памяти. */
let playerName = "";
export const setPlayerName = (name: string) => { playerName = name.trim(); };

export interface GuestSession { token: string; userId: string; expiresAt: number; }
export interface ChineseOptions { packs: 0 | 1 | 2; single: boolean; fast: boolean; }
export interface TableOptions { vip?: boolean; mode?: "throw-in" | "transfer" | "chinese"; secondTrump?: boolean; chinese?: ChineseOptions; }
export interface LobbyRoom extends TableOptions { private?: boolean; ownerName?: string; roomId: string; capacity: number; playerCount: number; status: string; createdAt: number; expiresAt: number; }
export interface Profile { name: string; games: number; losses: number; butterflies: number; vip?: boolean; key?: string; }
export async function saveProfile(apiUrl: string, token: string, name: string): Promise<Profile | null> {
  const body = await lobbyRequest<{ profile: Profile | null }>(apiUrl, token, "/lobby/profile", { method: "POST", body: JSON.stringify({ name }) });
  return body.profile;
}
export async function redeemVipPass(apiUrl: string, token: string, pass: string): Promise<boolean> {
  const body = await lobbyRequest<{ vip: boolean }>(apiUrl, token, "/lobby/vip", { method: "POST", body: JSON.stringify({ pass }) });
  return body.vip;
}
export async function deleteProfile(apiUrl: string, token: string): Promise<void> {
  await lobbyRequest(apiUrl, token, "/lobby/profile/delete", { method: "POST", body: "{}" });
}
export async function createGuestSession(apiUrl: string, token?: string, profileKey?: string): Promise<GuestSession> {
  const response = await fetch(new URL("/auth/guest", apiUrl), {
    method: "POST",
    headers: {
      ...(token ? { authorization: `Bearer ${token}` } : {}),
      ...(profileKey ? { "content-type": "application/json" } : {}),
    },
    ...(profileKey ? { body: JSON.stringify({ profileKey }) } : {}),
  });
  if (!response.ok) throw new Error(`GUEST_AUTH_${response.status}`);
  return response.json() as Promise<GuestSession>;
}
async function lobbyRequest<T>(apiUrl: string, token: string, path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(new URL(path, apiUrl), {
    ...init,
    headers: { authorization: `Bearer ${token}`, "content-type": "application/json", ...(init?.headers ?? {}) },
  });
  const body = await response.json() as T & { error?: string };
  if (!response.ok) throw new Error(body.error ?? `LOBBY_HTTP_${response.status}`);
  return body;
}
export async function listLobbyRooms(apiUrl: string, token: string): Promise<LobbyRoom[]> {
  const body = await lobbyRequest<{ rooms: LobbyRoom[] }>(apiUrl, token, "/lobby/rooms");
  return body.rooms;
}
export async function createLobbyRoom(apiUrl: string, token: string, capacity: number, code?: string, options: TableOptions = {}): Promise<LobbyRoom> {
  const body = await lobbyRequest<{ room: LobbyRoom }>(apiUrl, token, "/lobby/rooms", {
    method: "POST", body: JSON.stringify({ capacity, name: playerName, ...options, ...(code ? { code } : {}) }),
  });
  return body.room;
}
export interface SeatState extends TableOptions { status: "waiting" | "active" | "queued" | "over"; playing?: boolean; playerCount?: number; capacity?: number; }
const roomRequest = <T,>(apiUrl: string, token: string, path: string, roomId: string) =>
  lobbyRequest<T>(apiUrl, token, path, { method: "POST", body: JSON.stringify({ roomId, name: playerName }) });
export const enterLobbyRoom = (apiUrl: string, token: string, roomId: string) =>
  roomRequest<SeatState>(apiUrl, token, "/lobby/enter", roomId);
export const leaveLobbyRoom = (apiUrl: string, token: string, roomId: string) =>
  roomRequest<{ roomId: string }>(apiUrl, token, "/lobby/leave", roomId);
export const startLobbyRoom = (apiUrl: string, token: string, roomId: string) =>
  roomRequest<{ roomId: string }>(apiUrl, token, "/lobby/start", roomId);
export async function quickJoinLobbyRoom(apiUrl: string, token: string): Promise<LobbyRoom> {
  const body = await lobbyRequest<{ room: LobbyRoom }>(apiUrl, token, "/lobby/quick-join", {
    method: "POST", body: JSON.stringify({ name: playerName }),
  });
  return body.room;
}
export async function joinLobbyRoom(apiUrl: string, token: string, roomId: string, code?: string): Promise<LobbyRoom> {
  const body = await lobbyRequest<{ room: LobbyRoom }>(apiUrl, token, "/lobby/join", {
    method: "POST", body: JSON.stringify({ roomId, name: playerName, ...(code ? { code } : {}) }),
  });
  return body.room;
}

export type DurakSuit = "clubs" | "diamonds" | "hearts" | "spades";
export type DurakRank = 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14;
export interface DurakCard {
  id: string;
  suit: DurakSuit;
  rank: DurakRank;
}
export interface DurakPair {
  attack: DurakCard;
  defense?: DurakCard;
}
export interface DurakPlayerView {
  phase: "attack" | "defense" | "round-resolution" | "finished";
  you: { id: string; hand: DurakCard[] };
  players: { id: string; name?: string; handCount: number; connected: boolean }[];
  attackerId: string;
  defenderId: string;
  trumpCard: DurakCard;
  trumpSuit: DurakSuit;
  secondTrump?: { card?: DurakCard };
  trumpCardAvailable: boolean;
  table: DurakPair[];
  drawPileCount: number;
  discardCount: number;
  winnerIds: string[];
  loserId: string | null;
  /** The round is ending: a few seconds to throw in more cards. */
  closing?: "take" | "bito";
  /** Present only in Chinese Durak. */
  chinese?: {
    pile: DurakCard[];
    packs: Record<string, { count: number; next: number }>;
    single: boolean;
    fast: boolean;
    out: string[];
  };
}
export interface DurakRoomStateMessage {
  type: "room.joined" | "room.state" | "room.conflict";
  roomId: string;
  version: number;
  view: DurakPlayerView;
  events?: { type: string; [key: string]: unknown }[];
  deadline?: { playerId: string; deadlineAt: number } | null;
}
export interface DurakServerError {
  type: "error";
  code: string;
}
export type DurakMessage = DurakRoomStateMessage | DurakServerError | { type: "pong"; at: number }
  | { type: "chat"; from: string; kind: "sticker" | "emoji" | "text"; value: string }
  | { type: "wallet"; butterflies: number };

export class DurakConnection {
  private socket: WebSocket | null = null;
  private version = 0;
  private roomId = "";
  constructor(
    private readonly url: string,
    private readonly onMessage: (message: DurakMessage) => void,
    private readonly onStatus: (status: "connecting" | "connected" | "disconnected" | "error") => void,
    private readonly token?: string,
  ) {}

  connect(roomId: string, numericCode?: string): void {
    this.disconnect();
    this.roomId = roomId;
    this.onStatus("connecting");
    const socketUrl = new URL(this.url);
    if (this.token) socketUrl.searchParams.set("token", this.token);
    const socket = new WebSocket(socketUrl.toString());
    this.socket = socket;
    socket.addEventListener("open", () => {
      this.onStatus("connected");
      socket.send(JSON.stringify({
        type: "join",
        roomId,
        name: playerName,
        ...(numericCode ? { numericCode } : {}),
      }));
    });
    socket.addEventListener("message", (event) => {
      let message: DurakMessage;
      try {
        message = JSON.parse(String(event.data)) as DurakMessage;
      } catch {
        this.onStatus("error");
        return;
      }
      if ("version" in message && typeof message.version === "number") {
        this.version = message.version;
      }
      this.onMessage(message);
    });
    socket.addEventListener("error", () => this.onStatus("error"));
    socket.addEventListener("close", () => {
      if (this.socket === socket) this.onStatus("disconnected");
    });
  }

  action(action: { type: "attack" | "throw-in" | "transfer"; cardId: string } |
    { type: "defend"; pairIndex: number; cardId: string } |
    { type: "play" | "under"; cardIds: string[] } |
    { type: "blind"; index: number } |
    { type: "take" | "finish-attack" }): void {
    if (!this.socket || this.socket.readyState !== WebSocket.OPEN) {
      this.onStatus("disconnected");
      return;
    }
    this.socket.send(JSON.stringify({
      type: "action",
      roomId: this.roomId,
      commandId: globalThis.crypto?.randomUUID?.() ?? `cmd-${Date.now()}-${Math.random().toString(16).slice(2)}`,
      expectedVersion: this.version,
      action,
    }));
  }

  chat(kind: "sticker" | "emoji" | "text", value: string): void {
    if (this.socket?.readyState === WebSocket.OPEN) this.socket.send(JSON.stringify({ type: "chat", roomId: this.roomId, kind, value }));
  }

  disconnect(): void {
    if (this.socket) {
      this.socket.close(1000, "Client leaving room");
      this.socket = null;
    }
  }
}
