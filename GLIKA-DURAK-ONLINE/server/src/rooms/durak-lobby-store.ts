import { randomInt, randomUUID } from "node:crypto";
import type { PgPool } from "./postgres-durak-store.js";

export type LobbyVisibility = "public" | "invite";

export interface CreateLobbyRoomInput {
  readonly ownerUserId: string;
  readonly visibility: LobbyVisibility;
  readonly capacity: number;
  readonly expiresInMs?: number;
}

export interface LobbyRoomSummary {
  readonly roomId: string;
  readonly joinCode: string;
  readonly ownerUserId: string;
  readonly visibility: LobbyVisibility;
  readonly capacity: number;
  readonly playerCount: number;
  readonly status: "waiting" | "starting" | "active";
  readonly createdAt: number;
  readonly expiresAt: number;
}

interface LobbyRoomRow {
  room_id: string;
  join_code: string;
  owner_user_id: string;
  visibility: LobbyVisibility;
  capacity: number;
  status: "waiting" | "starting" | "active";
  player_count: string | number;
  created_at: Date | string;
  expires_at: Date | string;
}

const CODE_ALPHABET = "23456789ABCDEFGHJKLMNPQRSTUVWXYZ";
const DEFAULT_EXPIRY_MS = 30 * 60_000;
const MAX_EXPIRY_MS = 2 * 60 * 60_000;

function toTime(value: Date | string): number {
  return value instanceof Date ? value.getTime() : new Date(value).getTime();
}

function mapRoom(row: LobbyRoomRow): LobbyRoomSummary {
  return {
    roomId: row.room_id,
    joinCode: row.join_code.trim(),
    ownerUserId: row.owner_user_id,
    visibility: row.visibility,
    capacity: Number(row.capacity),
    playerCount: Number(row.player_count),
    status: row.status,
    createdAt: toTime(row.created_at),
    expiresAt: toTime(row.expires_at),
  };
}

function createJoinCode(): string {
  let code = "";
  for (let index = 0; index < 6; index += 1) {
    code += CODE_ALPHABET[randomInt(CODE_ALPHABET.length)];
  }
  return code;
}

/**
 * PostgreSQL-backed lobby reservations. Every seat allocation locks the
 * parent room row, so concurrent joins cannot overbook the last seat.
 * This class does not start a game or authorize WebSocket game membership.
 */
export class PostgresDurakLobbyStore {
  constructor(private readonly pool: PgPool, private readonly now: () => number = Date.now) {}

  async createRoom(input: CreateLobbyRoomInput): Promise<LobbyRoomSummary> {
    if (!input.ownerUserId || input.ownerUserId.length > 128) {
      throw new TypeError("A valid authenticated ownerUserId is required");
    }
    if (!Number.isInteger(input.capacity) || input.capacity < 2 || input.capacity > 6) {
      throw new RangeError("Lobby capacity must be between 2 and 6 players");
    }
    const expiresInMs = input.expiresInMs ?? DEFAULT_EXPIRY_MS;
    if (!Number.isSafeInteger(expiresInMs) || expiresInMs < 60_000 || expiresInMs > MAX_EXPIRY_MS) {
      throw new RangeError("Lobby expiry must be between 1 minute and 2 hours");
    }

    for (let attempt = 0; attempt < 5; attempt += 1) {
      const roomId = randomUUID();
      const joinCode = createJoinCode();
      const client = await this.pool.connect();
      try {
        await client.query("BEGIN");
        const inserted = await client.query<LobbyRoomRow>(
          `INSERT INTO durak_lobby_rooms
             (room_id, join_code, owner_user_id, mode, visibility, capacity, expires_at)
           VALUES ($1, $2, $3, 'throw-in', $4, $5, to_timestamp($6 / 1000.0))
           RETURNING room_id, join_code, owner_user_id, visibility, capacity, status,
                     created_at, expires_at, 1::bigint AS player_count`,
          [roomId, joinCode, input.ownerUserId, input.visibility, input.capacity, this.now() + expiresInMs],
        );
        await client.query(
          "INSERT INTO durak_lobby_seats (room_id, seat_number, user_id) VALUES ($1, 1, $2)",
          [roomId, input.ownerUserId],
        );
        await client.query("COMMIT");
        const row = inserted.rows[0];
        if (!row) throw new Error("Lobby room insert returned no row");
        return mapRoom(row);
      } catch (error) {
        await client.query("ROLLBACK");
        const code = (error as { code?: string }).code;
        if (code === "23505" && attempt < 4) continue;
        throw error;
      } finally {
        client.release();
      }
    }
    throw new Error("Could not allocate a unique lobby code");
  }

  async listPublicRooms(limit = 50): Promise<readonly LobbyRoomSummary[]> {
    if (!Number.isInteger(limit) || limit < 1 || limit > 100) {
      throw new RangeError("Lobby list limit must be between 1 and 100");
    }
    const currentTime = this.now();
    await this.pool.query(
      `UPDATE durak_lobby_rooms SET status = 'expired', updated_at = NOW()
       WHERE status = 'waiting' AND expires_at <= to_timestamp($1 / 1000.0)`,
      [currentTime],
    );
    const result = await this.pool.query<LobbyRoomRow>(
      `SELECT r.room_id, r.join_code, r.owner_user_id, r.visibility, r.capacity, r.status,
              COUNT(s.user_id)::bigint AS player_count, r.created_at, r.expires_at
       FROM durak_lobby_rooms r
       JOIN durak_lobby_seats s ON s.room_id = r.room_id
       WHERE r.visibility = 'public' AND r.status = 'waiting'
         AND r.expires_at > to_timestamp($1 / 1000.0)
       GROUP BY r.room_id
       HAVING COUNT(s.user_id) < r.capacity
       ORDER BY r.created_at DESC
       LIMIT $2`,
      [currentTime, limit],
    );
    return result.rows.map(mapRoom);
  }


  /** Read a full room left in starting state by an interrupted process. */
  async getStartingRoom(roomId: string): Promise<{ readonly playerIds: readonly string[]; readonly status: "starting" | "active" } | null> {
    const room = await this.pool.query<{ status: "starting" | "active"; capacity: number }>(
      "SELECT status, capacity FROM durak_lobby_rooms WHERE room_id = $1 AND status IN ('starting', 'active')",
      [roomId],
    );
    const row = room.rows[0];
    if (!row) return null;
    const seats = await this.pool.query<{ user_id: string }>(
      "SELECT user_id FROM durak_lobby_seats WHERE room_id = $1 ORDER BY seat_number",
      [roomId],
    );
    if (seats.rows.length !== row.capacity) return null;
    return { playerIds: seats.rows.map((seat) => seat.user_id), status: row.status };
  }

  /** Rooms to reconcile during process startup after a crash. */
  async listStartingRooms(): Promise<readonly { readonly roomId: string; readonly playerIds: readonly string[] }[]> {
    const rooms = await this.pool.query<{ room_id: string; capacity: number }>(
      "SELECT room_id, capacity FROM durak_lobby_rooms WHERE status = 'starting' ORDER BY updated_at",
    );
    const recovered: { roomId: string; playerIds: readonly string[] }[] = [];
    for (const room of rooms.rows) {
      const seats = await this.pool.query<{ user_id: string }>(
        "SELECT user_id FROM durak_lobby_seats WHERE room_id = $1 ORDER BY seat_number",
        [room.room_id],
      );
      if (seats.rows.length === room.capacity) {
        recovered.push({ roomId: room.room_id, playerIds: seats.rows.map((seat) => seat.user_id) });
      }
    }
    return recovered;
  }

  /** Atomically claim a full waiting table and return its ordered player seats. */
  async claimStart(roomId: string): Promise<readonly string[] | null> {
    const client = await this.pool.connect();
    try {
      await client.query("BEGIN");
      const room = await client.query<{ capacity: number; status: string; expires_at: Date | string }>(
        "SELECT capacity, status, expires_at FROM durak_lobby_rooms WHERE room_id = $1 FOR UPDATE",
        [roomId],
      );
      const row = room.rows[0];
      if (!row || row.status !== "waiting" || toTime(row.expires_at) <= this.now()) {
        await client.query("COMMIT");
        return null;
      }
      const seats = await client.query<{ user_id: string }>(
        "SELECT user_id FROM durak_lobby_seats WHERE room_id = $1 ORDER BY seat_number",
        [roomId],
      );
      if (seats.rows.length !== row.capacity) {
        await client.query("COMMIT");
        return null;
      }
      await client.query("UPDATE durak_lobby_rooms SET status = 'starting', updated_at = NOW() WHERE room_id = $1", [roomId]);
      await client.query("COMMIT");
      return seats.rows.map((seat) => seat.user_id);
    } catch (error) {
      await client.query("ROLLBACK");
      throw error;
    } finally {
      client.release();
    }
  }

  async markActive(roomId: string): Promise<void> {
    const result = await this.pool.query(
      "UPDATE durak_lobby_rooms SET status = 'active', updated_at = NOW() WHERE room_id = $1 AND status IN ('starting', 'active') RETURNING status",
      [roomId],
    );
    if (result.rowCount !== 1) throw new Error("Lobby room is not in starting state");
  }

  async getActiveRoomPolicy(roomId: string): Promise<{ visibility: "public"; mode: "throw-in"; capacity: number } | null> {
    const result = await this.pool.query<{ capacity: number }>(
      "SELECT capacity FROM durak_lobby_rooms WHERE room_id = $1 AND status = 'active'",
      [roomId],
    );
    const row = result.rows[0];
    return row ? { visibility: "public", mode: "throw-in", capacity: Number(row.capacity) } : null;
  }

  /** null means this is not a lobby-managed room; false means not a seated member. */
  async getRoomMembership(roomId: string, userId: string): Promise<boolean | null> {
    const result = await this.pool.query<{ member: boolean }>(
      `SELECT EXISTS (
         SELECT 1 FROM durak_lobby_rooms r
         JOIN durak_lobby_seats s ON s.room_id = r.room_id
         WHERE r.room_id = $1 AND r.status = 'active' AND s.user_id = $2
       ) AS member,
       EXISTS (SELECT 1 FROM durak_lobby_rooms WHERE room_id = $1 AND status IN ('waiting','starting','active')) AS managed`,
      [roomId, userId],
    );
    const row = result.rows[0] as ({ member: boolean; managed: boolean } | undefined);
    return row?.managed ? row.member : null;
  }

  async getActiveMembership(roomId: string, userId: string): Promise<boolean> {
    const result = await this.pool.query(
      `SELECT 1 FROM durak_lobby_rooms r
       JOIN durak_lobby_seats s ON s.room_id = r.room_id
       WHERE r.room_id = $1 AND r.status = 'active' AND s.user_id = $2`,
      [roomId, userId],
    );
    return result.rows.length === 1;
  }

  async joinByCode(userId: string, rawCode: string): Promise<LobbyRoomSummary | null> {
    if (!userId || userId.length > 128) throw new TypeError("A valid authenticated userId is required");
    const code = rawCode.trim().toUpperCase();
    if (!/^[23456789ABCDEFGHJKLMNPQRSTUVWXYZ]{6}$/.test(code)) return null;

    const client = await this.pool.connect();
    try {
      await client.query("BEGIN");
      const found = await client.query<{ room_id: string }>(
        "SELECT room_id FROM durak_lobby_rooms WHERE join_code = $1",
        [code],
      );
      const roomId = found.rows[0]?.room_id;
      if (!roomId) {
        await client.query("COMMIT");
        return null;
      }

      const locked = await client.query<LobbyRoomRow>(
        `SELECT r.room_id, r.join_code, r.owner_user_id, r.visibility, r.capacity, r.status,
                0::bigint AS player_count, r.created_at, r.expires_at
         FROM durak_lobby_rooms r WHERE r.room_id = $1 FOR UPDATE`,
        [roomId],
      );
      const row = locked.rows[0];
      if (!row || row.status !== "waiting" || toTime(row.expires_at) <= this.now()) {
        if (row?.status === "waiting") {
          await client.query(
            "UPDATE durak_lobby_rooms SET status = 'expired', updated_at = NOW() WHERE room_id = $1",
            [roomId],
          );
        }
        await client.query("COMMIT");
        return null;
      }

      // Take the count in a new READ COMMITTED statement after acquiring the
      // parent-row lock. A count subquery in the locking SELECT can retain the
      // pre-wait statement snapshot, letting two concurrent joins choose the
      // same seat number even though the room row itself is serialized.
      const currentSeats = await client.query<{ player_count: string }>(
        "SELECT COUNT(*)::bigint AS player_count FROM durak_lobby_seats WHERE room_id = $1",
        [roomId],
      );
      const count = Number(currentSeats.rows[0]?.player_count ?? 0);
      row.player_count = count;
      const existing = await client.query(
        "SELECT 1 FROM durak_lobby_seats WHERE room_id = $1 AND user_id = $2",
        [roomId, userId],
      );
      if (existing.rows.length === 0) {
        if (count >= row.capacity) {
          await client.query("COMMIT");
          return null;
        }
        await client.query(
          "INSERT INTO durak_lobby_seats (room_id, seat_number, user_id) VALUES ($1, $2, $3)",
          [roomId, count + 1, userId],
        );
        await client.query("UPDATE durak_lobby_rooms SET updated_at = NOW() WHERE room_id = $1", [roomId]);
        row.player_count = count + 1;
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
}
