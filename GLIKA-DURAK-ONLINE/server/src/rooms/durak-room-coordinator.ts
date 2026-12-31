import { randomUUID } from "node:crypto";
import {
  applyAction,
  removePlayer,
  isFullyDefended,
  resolveRound,
  resolveTurnTimeout,
  toPlayerView,
  type GameAction,
  type GameEvent,
  type GameState,
  type PlayerView,
} from "../game/engine/state.js";
import {
  type CommitResult,
  type DurableRoom,
  type PostgresDurakStore,
} from "./postgres-durak-store.js";
import { TurnClock, type TurnDeadline, type TurnDeadlineRepository } from "./turn-clock.js";

type ReconnectSnapshot = Awaited<ReturnType<PostgresDurakStore["getReconnectSnapshot"]>>;

export interface DurakRoomPersistence extends TurnDeadlineRepository {
  getDeadline(roomId: string): Promise<TurnDeadline | null>;
  createRoom(roomId: string, state: GameState, deadline?: TurnDeadline | null): Promise<DurableRoom>;
  loadRoom(roomId: string): Promise<DurableRoom | null>;
  commitTransition(input: {
    readonly roomId: string;
    readonly commandId: string;
    readonly expectedVersion: number;
    readonly nextState: GameState;
    readonly events: readonly GameEvent[];
    readonly deadline?: TurnDeadline | null;
  }): Promise<CommitResult>;
  getReconnectSnapshot(roomId: string, authenticatedPlayerId: string): Promise<ReconnectSnapshot>;
  reconnectPlayer(
    roomId: string,
    authenticatedPlayerId: string,
    commandId: string,
  ): Promise<{
    readonly commit: CommitResult;
    readonly snapshot: ReconnectSnapshot;
  }>;
  setPlayerConnected(
    roomId: string,
    playerId: string,
    connected: boolean,
    commandId: string,
  ): Promise<CommitResult>;
}

export interface DurakRoomCoordinatorOptions {
  readonly turnTimeoutMs: number;
  /** How long the last chance to throw in lasts. */
  readonly closingTimeoutMs?: number;
  readonly now?: () => number;
  readonly createTimeoutId?: () => string;
}

export type RoomCommandResult =
  | {
      readonly status: "committed" | "duplicate";
      readonly roomVersion: number;
      readonly view: PlayerView;
      readonly events: readonly GameEvent[];
    }
  | {
      readonly status: "version-conflict";
      readonly roomVersion: number | null;
      readonly view: PlayerView | null;
    }
  | { readonly status: "not-found" };

function activeTurnPlayer(state: GameState): string | null {
  if (state.phase === "attack") return state.attackerId;
  if (state.closing) return state.defenderId;
  if (state.phase === "defense") return isFullyDefended(state) ? state.attackerId : state.defenderId;
  return null;
}

/**
 * Coordinates the pure game engine, PostgreSQL transactions and server-owned
 * deadlines. Authentication and room membership authorization remain the
 * responsibility of the HTTP/WebSocket adapter before calling these methods.
 */
export class DurakRoomCoordinator {
  readonly clock: TurnClock;
  private readonly now: () => number;
  private readonly createTimeoutId: () => string;

  constructor(
    private readonly store: DurakRoomPersistence,
    private readonly options: DurakRoomCoordinatorOptions,
  ) {
    if (!Number.isSafeInteger(options.turnTimeoutMs) || options.turnTimeoutMs < 1_000) {
      throw new RangeError("turnTimeoutMs must be at least 1000ms");
    }
    this.now = options.now ?? Date.now;
    this.createTimeoutId = options.createTimeoutId ?? randomUUID;
    this.clock = new TurnClock(store, (deadline) => this.handleTimeout(deadline), this.now);
  }

  private timeoutListener: ((roomId: string, events: readonly GameEvent[]) => void) | null = null;

  /** The transport subscribes so that server-side timeouts reach connected players. */
  onTimeoutCommitted(listener: (roomId: string, events: readonly GameEvent[]) => void): void {
    this.timeoutListener = listener;
  }

  private abandonedCheck: ((roomId: string) => Promise<boolean>) | null = null;

  /** The transport knows whether anybody is still at the table. */
  setAbandonedCheck(check: (roomId: string) => Promise<boolean>): void {
    this.abandonedCheck = check;
  }

  /** Who is in the game at this table and whether it is over. */
  async getGame(roomId: string): Promise<{ readonly playerIds: readonly string[]; readonly over: boolean } | null> {
    const room = await this.store.loadRoom(roomId);
    return room
      ? { playerIds: room.state.players.map((player) => player.id), over: room.state.phase === "finished" }
      : null;
  }

  /** Replace a finished game with a new deal at the same table. No-op if one is already running. */
  async nextGame(roomId: string, initialState: GameState, commandId: string): Promise<boolean> {
    for (let attempt = 0; attempt < 5; attempt += 1) {
      const room = await this.store.loadRoom(roomId);
      if (!room) return false;
      if (room.state.phase !== "finished") return true;
      const deadline = this.makeDeadline(roomId, initialState, room.version + 1);
      const result = await this.store.commitTransition({
        roomId, commandId: `${commandId}:${attempt}`, expectedVersion: room.version,
        nextState: initialState, events: [], deadline,
      });
      if (result.status !== "version-conflict") {
        this.clock.syncPersisted(roomId, deadline);
        return true;
      }
    }
    return false;
  }

  /** Take a player out of a running game; the turn timer restarts for whoever is next. */
  async removePlayer(roomId: string, playerId: string, commandId: string): Promise<boolean> {
    for (let attempt = 0; attempt < 5; attempt += 1) {
      const room = await this.store.loadRoom(roomId);
      if (!room) return true;
      const nextState = removePlayer(room.state, playerId);
      if (nextState === room.state) return true;
      const deadline = this.makeDeadline(roomId, nextState, room.version + 1);
      const result = await this.store.commitTransition({
        roomId, commandId: `${commandId}:${attempt}`, expectedVersion: room.version,
        nextState, events: [], deadline,
      });
      if (result.status !== "version-conflict") {
        this.clock.syncPersisted(roomId, deadline);
        return true;
      }
    }
    return false;
  }

  /** Restore durable deadlines after the host has connected to PostgreSQL. */
  async start(): Promise<number> {
    return this.clock.restore();
  }

  /** Keep durable deadlines intact for a graceful process restart. */
  stop(): void {
    this.clock.stop();
  }

  /** Create the room and its first turn deadline in one database transaction. */
  async createRoom(roomId: string, initialState: GameState): Promise<DurableRoom> {
    const deadline = this.makeDeadline(roomId, initialState, 0);
    const room = await this.store.createRoom(roomId, initialState, deadline);
    this.clock.syncPersisted(roomId, deadline);
    return room;
  }

  /**
   * Idempotently ensure a lobby game exists after a process interruption.
   * If another worker created the room first, load its durable state and
   * restore its existing deadline rather than attempting a second deal.
   */
  async ensureRoom(roomId: string, initialState: GameState): Promise<DurableRoom> {
    const existing = await this.store.loadRoom(roomId);
    if (existing) {
      if (existing.state.players.map((player) => player.id).join("\\0") !== initialState.players.map((player) => player.id).join("\\0")) {
        throw new Error("Existing durable room membership does not match the lobby seats");
      }
      this.clock.syncPersisted(roomId, await this.store.getDeadline(roomId));
      return existing;
    }
    try {
      return await this.createRoom(roomId, initialState);
    } catch (error) {
      const raced = await this.store.loadRoom(roomId);
      if (!raced) throw error;
      if (raced.state.players.map((player) => player.id).join("\\0") !== initialState.players.map((player) => player.id).join("\\0")) {
        throw new Error("Concurrent durable room membership does not match the lobby seats");
      }
      this.clock.syncPersisted(roomId, await this.store.getDeadline(roomId));
      return raced;
    }
  }

  /**
   * Apply one authenticated player's action. The expected version is checked
   * before engine execution and again under the PostgreSQL room-row lock.
   */
  async submitAction(input: {
    readonly roomId: string;
    readonly playerId: string;
    readonly commandId: string;
    readonly expectedVersion: number;
    readonly action: GameAction;
  }): Promise<RoomCommandResult> {
    if (!input.commandId) throw new Error("commandId is required");
    const room = await this.store.loadRoom(input.roomId);
    if (!room) return { status: "not-found" };
    if (room.version !== input.expectedVersion) {
      // Probe the command id under the store's room lock. This makes retries
      // idempotent even when the first response was lost after commit.
      const duplicate = await this.store.commitTransition({
        roomId: input.roomId,
        commandId: input.commandId,
        expectedVersion: input.expectedVersion,
        nextState: room.state,
        events: [],
      });
      if (duplicate.status === "duplicate") {
        const snapshot = await this.store.getReconnectSnapshot(input.roomId, input.playerId);
        if (!snapshot) return { status: "not-found" };
        this.clock.syncPersisted(input.roomId, snapshot.deadline);
        return {
          status: "duplicate",
          roomVersion: snapshot.room.version,
          view: snapshot.view,
          events: [],
        };
      }
      return this.conflictSnapshot(input.roomId, input.playerId);
    }

    const applied = applyAction(room.state, input.playerId, input.action);
    let nextState = applied.state;
    const events: GameEvent[] = [...applied.events];
    if (nextState.phase === "round-resolution") {
      const resolved = resolveRound(nextState);
      nextState = resolved.state;
      events.push(...resolved.events);
    }

    const nextVersion = room.version + 1;
    const deadline = this.makeDeadline(input.roomId, nextState, nextVersion);
    const committed = await this.store.commitTransition({
      roomId: input.roomId,
      commandId: input.commandId,
      expectedVersion: room.version,
      nextState,
      events,
      deadline,
    });

    if (committed.status === "version-conflict") {
      return this.conflictSnapshot(input.roomId, input.playerId);
    }
    if (committed.status === "duplicate") {
      const snapshot = await this.store.getReconnectSnapshot(input.roomId, input.playerId);
      if (!snapshot) return { status: "not-found" };
      this.clock.syncPersisted(input.roomId, snapshot.deadline);
      return {
        status: "duplicate",
        roomVersion: snapshot.room.version,
        view: snapshot.view,
        events: [],
      };
    }

    this.clock.syncPersisted(input.roomId, deadline);
    return {
      status: "committed",
      roomVersion: committed.room.version,
      view: toPlayerView(committed.room.state, input.playerId),
      events,
    };
  }

  /** Return a fresh, player-private snapshot after authorization. */
  async getPlayerSnapshot(roomId: string, authenticatedPlayerId: string): Promise<ReconnectSnapshot> {
    return this.store.getReconnectSnapshot(roomId, authenticatedPlayerId);
  }

  /** Persist socket presence without resetting the active turn's deadline. */
  async setPlayerConnected(
    roomId: string,
    authenticatedPlayerId: string,
    connected: boolean,
    commandId: string,
  ): Promise<CommitResult> {
    const result = await this.store.setPlayerConnected(
      roomId, authenticatedPlayerId, connected, commandId,
    );
    if (result.status !== "version-conflict") {
      const snapshot = await this.store.getReconnectSnapshot(roomId, authenticatedPlayerId);
      if (snapshot) this.clock.syncPersisted(roomId, snapshot.deadline);
    }
    return result;
  }

  /** Mark a returning player online and send a private resync snapshot. */
  async reconnect(
    roomId: string,
    authenticatedPlayerId: string,
    commandId: string,
  ): Promise<{
    readonly status: CommitResult["status"];
    readonly roomVersion: number | null;
    readonly view: PlayerView | null;
    readonly deadline: TurnDeadline | null;
  }> {
    const result = await this.store.reconnectPlayer(roomId, authenticatedPlayerId, commandId);
    if (result.commit.status === "version-conflict") {
      return {
        status: "version-conflict",
        roomVersion: result.commit.current?.version ?? null,
        view: null,
        deadline: null,
      };
    }
    if (!result.snapshot) return { status: "version-conflict", roomVersion: null, view: null, deadline: null };
    this.clock.syncPersisted(roomId, result.snapshot.deadline);
    return {
      status: result.commit.status,
      roomVersion: result.snapshot.room.version,
      view: result.snapshot.view,
      deadline: result.snapshot.deadline,
    };
  }

  /**
   * Called only by TurnClock after it has atomically acquired the deadline
   * lease. State transition and deadline replacement/removal share one SQL
   * transaction, so a player action racing this timeout can win only once.
   */
  async handleTimeout(deadline: TurnDeadline): Promise<void> {
    const snapshot = await this.store.getReconnectSnapshot(deadline.roomId, deadline.playerId);
    if (!snapshot) return;

    const currentDeadline = snapshot.deadline;
    if (
      snapshot.room.version !== deadline.stateVersion
      || currentDeadline?.timeoutId !== deadline.timeoutId
      || currentDeadline.playerId !== deadline.playerId
    ) {
      this.clock.syncPersisted(deadline.roomId, currentDeadline);
      return;
    }

    if (this.abandonedCheck && await this.abandonedCheck(deadline.roomId)) {
      const closed = await this.store.commitTransition({
        roomId: deadline.roomId,
        commandId: `abandoned:${deadline.timeoutId}`,
        expectedVersion: snapshot.room.version,
        nextState: { ...snapshot.room.state, phase: "finished" },
        events: [],
        deadline: null,
      });
      if (closed.status === "committed") this.clock.syncPersisted(deadline.roomId, null);
      return;
    }

    const timedOut = resolveTurnTimeout(snapshot.room.state, deadline.playerId);
    let nextState = timedOut.state;
    const events: GameEvent[] = [...timedOut.events];
    if (nextState.phase === "round-resolution") {
      const resolved = resolveRound(nextState);
      nextState = resolved.state;
      events.push(...resolved.events);
    }

    const nextVersion = snapshot.room.version + 1;
    const nextDeadline = this.makeDeadline(deadline.roomId, nextState, nextVersion);
    const committed = await this.store.commitTransition({
      roomId: deadline.roomId,
      commandId: `timeout:${deadline.timeoutId}`,
      expectedVersion: snapshot.room.version,
      nextState,
      events,
      deadline: nextDeadline,
    });

    if (committed.status === "committed") {
      this.clock.syncPersisted(deadline.roomId, nextDeadline);
      this.timeoutListener?.(deadline.roomId, events);
      return;
    }

    // A player command or another timeout worker won the version race.
    const latest = await this.store.getReconnectSnapshot(deadline.roomId, deadline.playerId);
    if (latest) this.clock.syncPersisted(deadline.roomId, latest.deadline);
  }

  private makeDeadline(roomId: string, state: GameState, stateVersion: number): TurnDeadline | null {
    const playerId = activeTurnPlayer(state);
    if (!playerId) return null;
    return {
      roomId,
      playerId,
      stateVersion,
      timeoutId: this.createTimeoutId(),
      deadlineAt: this.now() + (state.closing ? this.options.closingTimeoutMs ?? 5_000 : this.options.turnTimeoutMs),
      leaseUntil: null,
    };
  }

  private async conflictSnapshot(roomId: string, playerId: string): Promise<RoomCommandResult> {
    const snapshot = await this.store.getReconnectSnapshot(roomId, playerId);
    if (!snapshot) return { status: "not-found" };
    this.clock.syncPersisted(roomId, snapshot.deadline);
    return {
      status: "version-conflict",
      roomVersion: snapshot.room.version,
      view: snapshot.view,
    };
  }
}
