import { toPlayerView, type GameEvent, type GameState } from "../../src/game/engine/state.js";
import type { DurakRoomPersistence } from "../../src/rooms/durak-room-coordinator.js";
import type {
  CommitResult,
  DurableRoom,
  PersistedRoomEvent,
} from "../../src/rooms/postgres-durak-store.js";
import type { TurnDeadline } from "../../src/rooms/turn-clock.js";

/** In-memory stand-in for PostgresDurakStore with the same version/idempotency contract. */
export class MemoryDurakStore implements DurakRoomPersistence {
  readonly rooms = new Map<string, DurableRoom>();
  readonly deadlines = new Map<string, TurnDeadline>();
  readonly commands = new Set<string>();
  readonly events: PersistedRoomEvent[] = [];
  private sequence = 0;

  async createRoom(roomId: string, state: GameState, deadline: TurnDeadline | null = null): Promise<DurableRoom> {
    const room = { roomId, version: 0, state, updatedAt: 1_000 };
    this.rooms.set(roomId, room);
    if (deadline) this.deadlines.set(roomId, deadline);
    return room;
  }
  async loadRoom(roomId: string): Promise<DurableRoom | null> { return this.rooms.get(roomId) ?? null; }
  async getDeadline(roomId: string): Promise<TurnDeadline | null> { return this.deadlines.get(roomId) ?? null; }

  async commitTransition(input: {
    roomId: string; commandId: string; expectedVersion: number; nextState: GameState;
    events: readonly GameEvent[]; deadline?: TurnDeadline | null;
  }): Promise<CommitResult> {
    const room = this.rooms.get(input.roomId);
    if (!room) return { status: "version-conflict", current: null };
    const commandKey = input.roomId + ":" + input.commandId;
    if (this.commands.has(commandKey)) return { status: "duplicate", room };
    if (room.version !== input.expectedVersion) return { status: "version-conflict", current: room };
    const next = { ...room, version: room.version + 1, state: input.nextState, updatedAt: 1_001 };
    this.rooms.set(input.roomId, next);
    this.commands.add(commandKey);
    this.events.push({
      sequence: ++this.sequence, commandId: input.commandId, version: next.version,
      events: input.events, createdAt: 1_001,
    });
    if (input.deadline === null) this.deadlines.delete(input.roomId);
    else if (input.deadline) this.deadlines.set(input.roomId, input.deadline);
    return { status: "committed", room: next };
  }

  async getReconnectSnapshot(roomId: string, playerId: string) {
    const room = this.rooms.get(roomId);
    if (!room) return null;
    const player = room.state.players.find((entry) => entry.id === playerId);
    if (!player) throw new Error("Player is not a member of this room");
    return { room, view: toPlayerView(room.state, playerId), deadline: this.deadlines.get(roomId) ?? null };
  }

  async setPlayerConnected(roomId: string, playerId: string, connected: boolean, commandId: string): Promise<CommitResult> {
    const room = this.rooms.get(roomId);
    if (!room) return { status: "version-conflict", current: null };
    if (!room.state.players.some((player) => player.id === playerId)) throw new Error("Player is not a member");
    const deadline = this.deadlines.get(roomId);
    const nextState = {
      ...room.state,
      players: room.state.players.map((player) => player.id === playerId ? { ...player, connected } : player),
    };
    return this.commitTransition({
      roomId, commandId, expectedVersion: room.version, nextState, events: [],
      deadline: deadline ? { ...deadline, stateVersion: room.version + 1, leaseUntil: null } : null,
    });
  }

  async reconnectPlayer(roomId: string, playerId: string, commandId: string) {
    const room = this.rooms.get(roomId);
    if (!room) return { commit: { status: "version-conflict", current: null } as CommitResult, snapshot: null };
    const deadline = this.deadlines.get(roomId);
    const nextState = {
      ...room.state,
      players: room.state.players.map((player) => player.id === playerId ? { ...player, connected: true } : player),
    };
    const commit = await this.commitTransition({
      roomId, commandId, expectedVersion: room.version, nextState, events: [],
      deadline: deadline ? { ...deadline, stateVersion: room.version + 1, leaseUntil: null } : null,
    });
    return { commit, snapshot: commit.status === "version-conflict" ? null : await this.getReconnectSnapshot(roomId, playerId) };
  }

  async save(deadline: TurnDeadline): Promise<void> { this.deadlines.set(deadline.roomId, deadline); }
  async remove(roomId: string, timeoutId: string): Promise<boolean> {
    if (this.deadlines.get(roomId)?.timeoutId !== timeoutId) return false;
    this.deadlines.delete(roomId); return true;
  }
  async listPending(): Promise<readonly TurnDeadline[]> { return [...this.deadlines.values()]; }
  async claimDue(deadline: TurnDeadline, now: number, leaseUntil: number): Promise<boolean> {
    const current = this.deadlines.get(deadline.roomId);
    if (!current || current.timeoutId !== deadline.timeoutId || current.stateVersion !== deadline.stateVersion ||
        current.deadlineAt > now || (current.leaseUntil ?? 0) > now) return false;
    this.deadlines.set(deadline.roomId, { ...current, leaseUntil });
    return true;
  }
  async complete(deadline: TurnDeadline): Promise<void> {
    if (this.deadlines.get(deadline.roomId)?.timeoutId === deadline.timeoutId) this.deadlines.delete(deadline.roomId);
  }
  async release(deadline: TurnDeadline): Promise<void> {
    if (this.deadlines.get(deadline.roomId)?.timeoutId === deadline.timeoutId) {
      this.deadlines.set(deadline.roomId, { ...deadline, leaseUntil: null });
    }
  }
}
