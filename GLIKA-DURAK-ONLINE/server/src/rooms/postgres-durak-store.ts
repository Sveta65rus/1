import type { GameEvent, GameState, PlayerView } from "../game/engine/state.js";
import { availableDrawCount, toPlayerView } from "../game/engine/state.js";
import type { TurnDeadline, TurnDeadlineRepository } from "./turn-clock.js";

/** Minimal structural subset of node-postgres; inject a Pool from the host server. */
export interface PgQueryResult<Row> {
  readonly rows: readonly Row[];
  readonly rowCount: number | null;
}
export interface PgQueryable {
  query<Row = Record<string, unknown>>(sql: string, values?: readonly unknown[]): Promise<PgQueryResult<Row>>;
}
export interface PgClient extends PgQueryable {
  release(): void;
}
export interface PgPool extends PgQueryable {
  connect(): Promise<PgClient>;
}

export interface DurableRoom {
  readonly roomId: string;
  readonly version: number;
  readonly state: GameState;
  readonly updatedAt: number;
}
export interface PersistedRoomEvent {
  readonly sequence: number;
  readonly commandId: string;
  readonly version: number;
  readonly events: readonly GameEvent[];
  readonly createdAt: number;
}
export type CommitResult =
  | { readonly status: "committed"; readonly room: DurableRoom }
  | { readonly status: "duplicate"; readonly room: DurableRoom }
  | { readonly status: "version-conflict"; readonly current: DurableRoom | null };

export interface CommitRoomTransition {
  readonly roomId: string;
  readonly commandId: string;
  readonly expectedVersion: number;
  readonly nextState: GameState;
  readonly events: readonly GameEvent[];
  /** null removes the current deadline; omitted leaves it unchanged. */
  readonly deadline?: TurnDeadline | null;
}

interface RoomRow {
  room_id: string;
  version: string | number;
  state: GameState;
  updated_at: Date | string | number;
}
interface EventRow {
  sequence: string | number;
  command_id: string;
  version: string | number;
  events: readonly GameEvent[];
  created_at: Date | string | number;
}
interface DeadlineRow {
  room_id: string;
  player_id: string;
  state_version: string | number;
  timeout_id: string;
  deadline_at: Date | string | number;
  claimed_until: Date | string | number | null;
}

function timestamp(value: Date | string | number): number {
  return value instanceof Date ? value.getTime() : typeof value === "number" ? value : new Date(value).getTime();
}
function mapRoom(row: RoomRow): DurableRoom {
  return {
    roomId: row.room_id,
    version: Number(row.version),
    state: row.state,
    updatedAt: timestamp(row.updated_at),
  };
}
function mapDeadline(row: DeadlineRow): TurnDeadline {
  return {
    roomId: row.room_id,
    playerId: row.player_id,
    stateVersion: Number(row.state_version),
    timeoutId: row.timeout_id,
    deadlineAt: timestamp(row.deadline_at),
    leaseUntil: row.claimed_until === null ? null : timestamp(row.claimed_until),
  };
}

const WIN_REWARD = 20;
const LOSS_REWARD = 10;

/**
 * Who has just finished playing, whether they lost and how many butterflies they
 * earn. Quitting with cards in hand is a loss and earns nothing; a draw earns nothing.
 */
function scoreChanges(before: GameState, after: GameState): [string, number, number][] {
  if (before.phase === "finished") return [];
  const staying = new Set(after.players.map((player) => player.id));
  const deckEmpty = availableDrawCount(before) === 0;
  const changes: [string, number, number][] = before.players
    .filter((player) => !staying.has(player.id))
    .map((player) => (before.chinese ? before.chinese.out.includes(player.id) : deckEmpty && player.hand.length === 0) ? [player.id, 0, WIN_REWARD] : [player.id, 1, 0]);
  if (after.phase === "finished") {
    for (const player of after.players) {
      const lost = player.id === after.loserId;
      changes.push([player.id, lost ? 1 : 0, lost ? LOSS_REWARD : after.loserId === null ? 0 : WIN_REWARD]);
    }
  }
  // one lock order for all rooms
  return changes.sort(([a], [b]) => a.localeCompare(b));
}

/**
 * PostgreSQL-backed room state, command deduplication, event journal and
 * turn-deadline repository. The host must authenticate room membership before
 * exposing snapshots or invoking connection-state changes.
 */
export class PostgresDurakStore implements TurnDeadlineRepository {
  constructor(private readonly pool: PgPool) {}

  async createRoom(roomId: string, state: GameState, deadline: TurnDeadline | null = null): Promise<DurableRoom> {
    if (deadline && (deadline.roomId !== roomId || deadline.stateVersion !== 0)) {
      throw new Error("Initial deadline must match room ID and version 0");
    }
    const client = await this.pool.connect();
    try {
      await client.query("BEGIN");
      const result = await client.query<RoomRow>(
        `INSERT INTO durak_rooms (room_id, version, state, status)
         VALUES ($1, 0, $2::jsonb, $3)
         RETURNING room_id, version, state, updated_at`,
        [roomId, JSON.stringify(state), state.phase === "finished" ? "finished" : "active"],
      );
      const row = result.rows[0];
      if (!row) throw new Error("Room insert returned no row");
      if (deadline) {
        await client.query(
          `INSERT INTO durak_turn_deadlines
             (room_id, player_id, state_version, timeout_id, deadline_at, claimed_until)
           VALUES ($1, $2, $3, $4, to_timestamp($5 / 1000.0), NULL)`,
          [deadline.roomId, deadline.playerId, deadline.stateVersion, deadline.timeoutId, deadline.deadlineAt],
        );
      }
      await client.query("COMMIT");
      return mapRoom(row);
    } catch (error) {
      await client.query("ROLLBACK");
      throw error;
    } finally {
      client.release();
    }
  }

  async loadRoom(roomId: string): Promise<DurableRoom | null> {
    const result = await this.pool.query<RoomRow>(
      "SELECT room_id, version, state, updated_at FROM durak_rooms WHERE room_id = $1",
      [roomId],
    );
    return result.rows[0] ? mapRoom(result.rows[0]) : null;
  }

  /** Commit state, event journal, command idempotency and deadline in one transaction. */
  async commitTransition(input: CommitRoomTransition): Promise<CommitResult> {
    if (!input.roomId || !input.commandId) throw new Error("roomId and commandId are required");
    if (!Number.isSafeInteger(input.expectedVersion) || input.expectedVersion < 0) {
      throw new RangeError("expectedVersion must be a non-negative safe integer");
    }
    const client = await this.pool.connect();
    try {
      await client.query("BEGIN");
      // Serialize all commands for this room before checking the idempotency key.
      const locked = await client.query<RoomRow>(
        "SELECT room_id, version, state, updated_at FROM durak_rooms WHERE room_id = $1 FOR UPDATE",
        [input.roomId],
      );
      const lockedRoom = locked.rows[0] ? mapRoom(locked.rows[0]) : null;
      if (!lockedRoom) {
        await client.query("ROLLBACK");
        return { status: "version-conflict", current: null };
      }
      const duplicate = await client.query<{ committed_version: string | number }>(
        "SELECT committed_version FROM durak_commands WHERE room_id = $1 AND command_id = $2",
        [input.roomId, input.commandId],
      );
      if (duplicate.rows.length > 0) {
        await client.query("COMMIT");
        return { status: "duplicate", room: lockedRoom };
      }

      const updated = await client.query<RoomRow>(
        `UPDATE durak_rooms
         SET state = $3::jsonb, version = version + 1,
             status = $4, updated_at = NOW()
         WHERE room_id = $1 AND version = $2
         RETURNING room_id, version, state, updated_at`,
        [input.roomId, input.expectedVersion, JSON.stringify(input.nextState),
          input.nextState.phase === "finished" ? "finished" : "active"],
      );
      const row = updated.rows[0];
      if (!row) {
        await client.query("ROLLBACK");
        return { status: "version-conflict", current: lockedRoom };
      }

      const version = Number(row.version);
      await client.query(
        `INSERT INTO durak_commands (room_id, command_id, committed_version)
         VALUES ($1, $2, $3)`,
        [input.roomId, input.commandId, version],
      );
      await client.query(
        `INSERT INTO durak_room_events (room_id, command_id, version, events)
         VALUES ($1, $2, $3, $4::jsonb)`,
        [input.roomId, input.commandId, version, JSON.stringify(input.events)],
      );

      for (const [userId, lost, reward] of scoreChanges(lockedRoom.state, input.nextState)) {
        await client.query(
          "UPDATE durak_profiles SET games = games + 1, losses = losses + $2, butterflies = butterflies + $3 WHERE user_id = $1",
          [userId, lost, reward],
        );
      }

      if (input.deadline === null) {
        await client.query("DELETE FROM durak_turn_deadlines WHERE room_id = $1", [input.roomId]);
      } else if (input.deadline) {
        const d = input.deadline;
        if (d.roomId !== input.roomId || d.stateVersion !== version) {
          throw new Error("Deadline must match the committed room ID and next state version");
        }
        await client.query(
          `INSERT INTO durak_turn_deadlines
             (room_id, player_id, state_version, timeout_id, deadline_at, claimed_until)
           VALUES ($1, $2, $3, $4, to_timestamp($5 / 1000.0), NULL)
           ON CONFLICT (room_id) DO UPDATE SET
             player_id = EXCLUDED.player_id,
             state_version = EXCLUDED.state_version,
             timeout_id = EXCLUDED.timeout_id,
             deadline_at = EXCLUDED.deadline_at,
             claimed_until = NULL`,
          [d.roomId, d.playerId, d.stateVersion, d.timeoutId, d.deadlineAt],
        );
      }

      await client.query("COMMIT");
      return { status: "committed", room: mapRoom(row) };
    } catch (error) {
      await client.query("ROLLBACK");
      throw error;
    } finally {
      client.release();
    }
  }

  /** Reconnect snapshot: full private hand is projected only for the authenticated player. */
  async getReconnectSnapshot(roomId: string, authenticatedPlayerId: string): Promise<{
    readonly room: DurableRoom;
    readonly view: PlayerView;
    readonly deadline: TurnDeadline | null;
  } | null> {
    const client = await this.pool.connect();
    try {
      await client.query("BEGIN ISOLATION LEVEL REPEATABLE READ READ ONLY");
      const roomResult = await client.query<RoomRow>(
        "SELECT room_id, version, state, updated_at FROM durak_rooms WHERE room_id = $1",
        [roomId],
      );
      const row = roomResult.rows[0];
      if (!row) {
        await client.query("COMMIT");
        return null;
      }
      const room = mapRoom(row);
      if (!room.state.players.some((entry) => entry.id === authenticatedPlayerId)) {
        throw new Error("Player is not a member of this room");
      }
      const deadlineResult = await client.query<DeadlineRow>(
        `SELECT room_id, player_id, state_version, timeout_id,
                deadline_at, claimed_until
         FROM durak_turn_deadlines WHERE room_id = $1`,
        [roomId],
      );
      await client.query("COMMIT");
      return {
        room,
        view: toPlayerView(room.state, authenticatedPlayerId),
        deadline: deadlineResult.rows[0] ? mapDeadline(deadlineResult.rows[0]) : null,
      };
    } catch (error) {
      await client.query("ROLLBACK");
      throw error;
    } finally {
      client.release();
    }
  }

  /** Connection status is durable and versioned, but does not reset a turn deadline. */
  async getDeadline(roomId: string): Promise<TurnDeadline | null> {
    const result = await this.pool.query<DeadlineRow>(
      `SELECT room_id, player_id, state_version, timeout_id,
              deadline_at, claimed_until
       FROM durak_turn_deadlines WHERE room_id = $1`,
      [roomId],
    );
    return result.rows[0] ? mapDeadline(result.rows[0]) : null;
  }

  async setPlayerConnected(
    roomId: string,
    playerId: string,
    connected: boolean,
    commandId: string,
  ): Promise<CommitResult> {
    const room = await this.loadRoom(roomId);
    if (!room) return { status: "version-conflict", current: null };
    if (!room.state.players.some((player) => player.id === playerId)) {
      throw new Error("Player is not a member of this room");
    }
    const currentDeadline = await this.getDeadline(roomId);
    const nextState: GameState = {
      ...room.state,
      players: room.state.players.map((player) => player.id === playerId
        ? { ...player, connected }
        : player),
    };
    return this.commitTransition({
      roomId,
      commandId,
      expectedVersion: room.version,
      nextState,
      events: [],
      deadline: currentDeadline
        ? { ...currentDeadline, stateVersion: room.version + 1, leaseUntil: null }
        : null,
    });
  }

  /**
   * Mark the authenticated member online, then return a private resync snapshot.
   * The caller supplies a stable commandId; this method retries transient version conflicts.
   */
  async reconnectPlayer(
    roomId: string,
    authenticatedPlayerId: string,
    commandId: string,
  ): Promise<{
    readonly commit: CommitResult;
    readonly snapshot: Awaited<ReturnType<PostgresDurakStore["getReconnectSnapshot"]>>;
  }> {
    // Two players commonly reconnect at the same time after a table starts.
    // Presence updates are versioned room transitions, so one may lose the
    // optimistic concurrency race. Retry against the latest snapshot instead
    // of reporting a false membership error to a valid seated player.
    let commit: CommitResult = { status: "version-conflict", current: null };
    for (let attempt = 0; attempt < 5; attempt += 1) {
      const retryCommandId = attempt === 0 ? commandId : `${commandId}:reconnect:${attempt}`;
      commit = await this.setPlayerConnected(roomId, authenticatedPlayerId, true, retryCommandId);
      if (commit.status !== "version-conflict") {
        const snapshot = await this.getReconnectSnapshot(roomId, authenticatedPlayerId);
        return { commit, snapshot };
      }
    }
    return { commit, snapshot: null };
  }

  /** List active room IDs for boot-time state restoration. */
  async listActiveRooms(): Promise<readonly string[]> {
    const result = await this.pool.query<{ room_id: string }>(
      "SELECT room_id FROM durak_rooms WHERE status = 'active' ORDER BY updated_at",
    );
    return result.rows.map((row) => row.room_id);
  }

  async save(deadline: TurnDeadline): Promise<void> {
    const result = await this.pool.query(
      `INSERT INTO durak_turn_deadlines
         (room_id, player_id, state_version, timeout_id, deadline_at, claimed_until)
       VALUES ($1, $2, $3, $4, to_timestamp($5 / 1000.0), NULL)
       ON CONFLICT (room_id) DO UPDATE SET
         player_id = EXCLUDED.player_id,
         state_version = EXCLUDED.state_version,
         timeout_id = EXCLUDED.timeout_id,
         deadline_at = EXCLUDED.deadline_at,
         claimed_until = CASE
           WHEN EXCLUDED.state_version > durak_turn_deadlines.state_version THEN NULL
           ELSE durak_turn_deadlines.claimed_until
         END
       WHERE EXCLUDED.state_version > durak_turn_deadlines.state_version
          OR (EXCLUDED.state_version = durak_turn_deadlines.state_version
              AND EXCLUDED.timeout_id = durak_turn_deadlines.timeout_id)`,
      [deadline.roomId, deadline.playerId, deadline.stateVersion, deadline.timeoutId, deadline.deadlineAt],
    );
    if (result.rowCount !== 1) throw new Error("Refusing to overwrite a newer turn deadline");
  }

  async remove(roomId: string, timeoutId: string): Promise<boolean> {
    const result = await this.pool.query(
      "DELETE FROM durak_turn_deadlines WHERE room_id = $1 AND timeout_id = $2",
      [roomId, timeoutId],
    );
    return result.rowCount === 1;
  }

  async listPending(): Promise<readonly TurnDeadline[]> {
    const result = await this.pool.query<DeadlineRow>(
      `SELECT room_id, player_id, state_version, timeout_id,
              deadline_at, claimed_until
       FROM durak_turn_deadlines ORDER BY deadline_at`,
    );
    return result.rows.map(mapDeadline);
  }

  async claimDue(deadline: TurnDeadline, now: number, leaseUntil: number): Promise<boolean> {
    const result = await this.pool.query(
      `UPDATE durak_turn_deadlines
       SET claimed_until = to_timestamp($6 / 1000.0)
       WHERE room_id = $1 AND timeout_id = $2 AND state_version = $3
         AND player_id = $4 AND deadline_at <= to_timestamp($5 / 1000.0)
         AND (claimed_until IS NULL OR claimed_until <= to_timestamp($5 / 1000.0))`,
      [deadline.roomId, deadline.timeoutId, deadline.stateVersion, deadline.playerId, now, leaseUntil],
    );
    return result.rowCount === 1;
  }

  async complete(deadline: TurnDeadline): Promise<void> {
    await this.pool.query(
      "DELETE FROM durak_turn_deadlines WHERE room_id = $1 AND timeout_id = $2 AND state_version = $3",
      [deadline.roomId, deadline.timeoutId, deadline.stateVersion],
    );
  }

  async release(deadline: TurnDeadline): Promise<void> {
    await this.pool.query(
      `UPDATE durak_turn_deadlines SET claimed_until = NULL
       WHERE room_id = $1 AND timeout_id = $2 AND state_version = $3`,
      [deadline.roomId, deadline.timeoutId, deadline.stateVersion],
    );
  }

  async getRoomEvents(roomId: string, afterSequence = 0): Promise<readonly PersistedRoomEvent[]> {
    const result = await this.pool.query<EventRow>(
      `SELECT sequence, command_id, version, events, created_at
       FROM durak_room_events WHERE room_id = $1 AND sequence > $2
       ORDER BY sequence`,
      [roomId, afterSequence],
    );
    return result.rows.map((row) => ({
      sequence: Number(row.sequence),
      commandId: row.command_id,
      version: Number(row.version),
      events: row.events,
      createdAt: timestamp(row.created_at),
    }));
  }
}
