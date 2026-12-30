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
  players: { id: string; handCount: number; connected: boolean }[];
  attackerId: string;
  defenderId: string;
  trumpCard: DurakCard;
  trumpSuit: DurakSuit;
  trumpCardAvailable: boolean;
  table: DurakPair[];
  drawPileCount: number;
  discardCount: number;
  winnerIds: string[];
  loserId: string | null;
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
export type DurakMessage = DurakRoomStateMessage | DurakServerError | { type: "pong"; at: number };

export class DurakConnection {
  private socket: WebSocket | null = null;
  private version = 0;
  private roomId = "";
  constructor(
    private readonly url: string,
    private readonly onMessage: (message: DurakMessage) => void,
    private readonly onStatus: (status: "connecting" | "connected" | "disconnected" | "error") => void,
  ) {}

  connect(roomId: string, numericCode?: string): void {
    this.disconnect();
    this.roomId = roomId;
    this.onStatus("connecting");
    const socket = new WebSocket(this.url);
    this.socket = socket;
    socket.addEventListener("open", () => {
      this.onStatus("connected");
      socket.send(JSON.stringify({
        type: "join",
        roomId,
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

  disconnect(): void {
    if (this.socket) {
      this.socket.close(1000, "Client leaving room");
      this.socket = null;
    }
  }
}
