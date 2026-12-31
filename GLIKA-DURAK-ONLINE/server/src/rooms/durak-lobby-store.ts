import { randomUUID } from "node:crypto";
import type { ChineseOptions } from "../game/engine/chinese.js";
import type { PgPool } from "./postgres-durak-store.js";

export interface CreateLobbyRoomInput {
  readonly ownerUserId: string;
  readonly capacity: number;
  readonly expiresInMs?: number;
  /** Set for a private table. */
  readonly codeHash?: string;
  readonly vip?: boolean;
  readonly mode?: "throw-in" | "transfer" | "chinese";
  readonly secondTrump?: boolean;
  readonly chinese?: ChineseOptions;
}

export interface TableRules { readonly vip: boolean; readonly mode: "throw-in" | "transfer" | "chinese"; readonly secondTrump: boolean; readonly chinese?: ChineseOptions; }

export interface LobbyRoomSummary {
  readonly roomId: string;
  readonly ownerUserId: string;
  readonly capacity: number;
  readonly playerCount: number;
  readonly private: boolean;
  readonly vip: boolean;
  readonly mode: "throw-in" | "transfer" | "chinese";
  readonly secondTrump: boolean;
  readonly status: "waiting" | "starting" | "active";
  readonly createdAt: number;
  readonly expiresAt: number;
}

interface LobbyRoomRow {
  room_id: string;
  owner_user_id: string;
  capacity: number;
  status: "waiting" | "starting" | "active";
  player_count: string | number;
  created_at: Date | string;
  expires_at: Date | string;
  code_hash?: string | null;
  vip?: boolean;
  mode?: "throw-in" | "transfer" | "chinese";
  second_trump?: boolean;
}

const DEFAULT_EXPIRY_MS = 30 * 60_000;
const MAX_EXPIRY_MS = 2 * 60 * 60_000;
/** A waiting player whose page has been silent this long has left the table. */
const SEAT_SILENCE_MS = 2 * 60_000;

function toTime(value: Date | string): number {
  return value instanceof Date ? value.getTime() : new Date(value).getTime();
}

function mapRoom(row: LobbyRoomRow): LobbyRoomSummary {
  return {
    roomId: row.room_id,
    ownerUserId: row.owner_user_id,
    capacity: Number(row.capacity),
    playerCount: Number(row.player_count),
    status: row.status,
    private: Boolean(row.code_hash),
    vip: Boolean(row.vip),
    mode: row.mode ?? "throw-in",
    secondTrump: Boolean(row.second_trump),
    createdAt: toTime(row.created_at),
    expiresAt: toTime(row.expires_at),
  };
}



/**
 * PostgreSQL-backed lobby reservations. Every seat allocation locks the
 * parent room row, so concurrent joins cannot overbook the last seat.
 * This class does not start a game or authorize WebSocket game membership.
 */
export class PostgresDurakLobbyStore {
  constructor(private readonly pool: PgPool, private readonly now: () => number = Date.now) {}

  async createRoom(input: CreateLobbyRoomInput): Promise<LobbyRoomSummary> {
    if (!input.ownerUserId || input.ownerUserId.length > 128) throw new TypeError("A valid authenticated ownerUserId is required");
    if (!Number.isInteger(input.capacity) || input.capacity < 2 || input.capacity > 6) throw new RangeError("Lobby capacity must be between 2 and 6 players");
    const expiresInMs = input.expiresInMs ?? DEFAULT_EXPIRY_MS;
    if (!Number.isSafeInteger(expiresInMs) || expiresInMs < 60_000 || expiresInMs > MAX_EXPIRY_MS) throw new RangeError("Lobby expiry must be between 1 minute and 2 hours");
    const roomId = randomUUID();
    const client = await this.pool.connect();
    try {
      await client.query("BEGIN");
      const inserted = await client.query<LobbyRoomRow>(
        `INSERT INTO durak_lobby_rooms (room_id, owner_user_id, mode, capacity, expires_at, code_hash, vip, second_trump,
           chinese_packs, chinese_single, chinese_fast)
         VALUES ($1, $2, $6, $3, to_timestamp($4 / 1000.0), $5, $7, $8, $9, $10, $11)
         RETURNING room_id, owner_user_id, capacity, status, created_at, expires_at, code_hash, vip, mode, second_trump, 1::bigint AS player_count`,
        [roomId, input.ownerUserId, input.capacity, this.now() + expiresInMs, input.codeHash ?? null,
          input.mode ?? "throw-in", input.vip ?? false, input.secondTrump ?? false,
          input.chinese?.packs ?? 1, input.chinese?.single ?? false, input.chinese?.fast ?? false],
      );
      await client.query("INSERT INTO durak_lobby_seats (room_id, seat_number, user_id) VALUES ($1, 1, $2)", [roomId, input.ownerUserId]);
      await client.query("COMMIT");
      const row = inserted.rows[0];
      if (!row) throw new Error("Lobby room insert returned no row");
      return mapRoom(row);
    } catch (error) {
      await client.query("ROLLBACK");
      throw error;
    } finally { client.release(); }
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
    const silent = await this.pool.query<{ room_id: string; user_id: string }>(
      `SELECT s.room_id, s.user_id FROM durak_lobby_seats s
       JOIN durak_lobby_rooms r ON r.room_id = s.room_id
       WHERE s.last_seen <= to_timestamp($1 / 1000.0)
         AND (r.status = 'waiting' OR (r.status = 'active' AND NOT EXISTS (
               SELECT 1 FROM durak_rooms g
               WHERE g.room_id = r.room_id
                 AND (g.status = 'active' OR g.updated_at > to_timestamp($1 / 1000.0))
                 AND g.state->'players' @> jsonb_build_array(jsonb_build_object('id', s.user_id)))))`,
      [currentTime - SEAT_SILENCE_MS],
    );
    for (const seat of silent.rows) await this.leaveRoom(seat.user_id, seat.room_id);
    const result = await this.pool.query<LobbyRoomRow>(
      `SELECT r.room_id, r.owner_user_id, r.capacity, r.status,
              COUNT(s.user_id)::bigint AS player_count, r.created_at, r.expires_at, r.code_hash, r.vip, r.mode, r.second_trump
       FROM durak_lobby_rooms r
       JOIN durak_lobby_seats s ON s.room_id = r.room_id
       WHERE (r.status = 'waiting' AND r.expires_at > to_timestamp($1 / 1000.0))
          OR r.status = 'active' 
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
    if (seats.rows.length < 2) return null;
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
      if (seats.rows.length >= 2) {
        recovered.push({ roomId: room.room_id, playerIds: seats.rows.map((seat) => seat.user_id) });
      }
    }
    return recovered;
  }

  /** Atomically claim a full waiting table and return its ordered player seats. */
  async claimStart(roomId: string, minPlayers?: number): Promise<readonly string[] | null> {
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
      if (seats.rows.length < (minPlayers ?? row.capacity)) {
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

  /** Heartbeat from a seated player; null when the table is gone or they are not at it. */
  async touchSeat(roomId: string, userId: string): Promise<{ playerCount: number; capacity: number } | null> {
    const result = await this.pool.query<{ capacity: number; player_count: string }>(
      `UPDATE durak_lobby_seats s SET last_seen = to_timestamp($3 / 1000.0)
       FROM durak_lobby_rooms r
       WHERE s.room_id = $1 AND s.user_id = $2 AND r.room_id = s.room_id
         AND r.status IN ('waiting', 'starting', 'active')
       RETURNING r.capacity,
         (SELECT COUNT(*) FROM durak_lobby_seats x WHERE x.room_id = s.room_id) AS player_count`,
      [roomId, userId, this.now()],
    );
    const row = result.rows[0];
    return row ? { playerCount: Number(row.player_count), capacity: Number(row.capacity) } : null;
  }

  /** Give up a seat; an empty table is closed. The game itself is updated by the caller. */
  async leaveRoom(userId: string, roomId: string): Promise<void> {
    const client = await this.pool.connect();
    try {
      await client.query("BEGIN");
      const room = await client.query<{ status: string }>(
        "SELECT status FROM durak_lobby_rooms WHERE room_id = $1 FOR UPDATE", [roomId]);
      const status = room.rows[0]?.status;
      if (status === "waiting" || status === "active") {
        const seats = await client.query<{ user_id: string }>(
          "SELECT user_id FROM durak_lobby_seats WHERE room_id = $1 ORDER BY seat_number", [roomId]);
        const left = seats.rows.map((seat) => seat.user_id).filter((id) => id !== userId);
        if (left.length < seats.rows.length) {
          await client.query("DELETE FROM durak_lobby_seats WHERE room_id = $1 AND user_id = $2", [roomId, userId]);
          // Seat numbers stay 1..n so the next join cannot collide.
          for (let index = 0; index < left.length; index += 1) {
            await client.query("UPDATE durak_lobby_seats SET seat_number = $3 WHERE room_id = $1 AND user_id = $2",
              [roomId, left[index], index + 1]);
          }
          if (left.length === 0) {
            await client.query("UPDATE durak_lobby_rooms SET status = $2, updated_at = NOW() WHERE room_id = $1",
              [roomId, status === "active" ? "finished" : "cancelled"]);
          }
        }
      }
      await client.query("COMMIT");
    } catch (error) { await client.query("ROLLBACK"); throw error; }
    finally { client.release(); }
  }

  async getTableRules(roomId: string): Promise<TableRules> {
    const result = await this.pool.query<{
      vip: boolean; mode: "throw-in" | "transfer" | "chinese"; second_trump: boolean;
      chinese_packs: number; chinese_single: boolean; chinese_fast: boolean;
    }>("SELECT vip, mode, second_trump, chinese_packs, chinese_single, chinese_fast FROM durak_lobby_rooms WHERE room_id = $1", [roomId]);
    const row = result.rows[0];
    return {
      vip: Boolean(row?.vip), mode: row?.mode ?? "throw-in", secondTrump: Boolean(row?.second_trump),
      ...(row?.mode === "chinese" ? { chinese: {
        packs: Number(row.chinese_packs) as ChineseOptions["packs"], single: row.chinese_single, fast: row.chinese_fast,
      } } : {}),
    };
  }

  async getCodeHash(roomId: string): Promise<string | null> {
    const result = await this.pool.query<{ code_hash: string | null }>(
      "SELECT code_hash FROM durak_lobby_rooms WHERE room_id = $1", [roomId]);
    return result.rows[0]?.code_hash ?? null;
  }

  /** Before a new deal: the players who are still here, in seat order; everyone else gives up the seat. */
  async keepPresentPlayers(roomId: string, silenceMs = 30_000): Promise<readonly string[]> {
    const seats = await this.pool.query<{ user_id: string; present: boolean }>(
      `SELECT user_id, last_seen > to_timestamp($2 / 1000.0) AS present
       FROM durak_lobby_seats WHERE room_id = $1 ORDER BY seat_number`,
      [roomId, this.now() - silenceMs],
    );
    const present = seats.rows.filter((seat) => seat.present).map((seat) => seat.user_id);
    if (present.length >= 2) {
      for (const seat of seats.rows) {
        if (!seat.present) await this.leaveRoom(seat.user_id, roomId);
      }
    }
    return present;
  }

  /** Close a running table that everybody has left. */
  async finishRoom(roomId: string): Promise<void> {
    await this.pool.query(
      "UPDATE durak_lobby_rooms SET status = 'finished', updated_at = NOW() WHERE room_id = $1 AND status = 'active'", [roomId]);
  }

  async joinRoom(userId: string, roomId: string): Promise<LobbyRoomSummary | null> {
    if (!userId || userId.length > 128) throw new TypeError("A valid authenticated userId is required");
    if (!roomId || roomId.length > 80) return null;
    const client = await this.pool.connect();
    try {
      await client.query("BEGIN");
      const locked = await client.query<LobbyRoomRow>(
        `SELECT room_id, owner_user_id, capacity, status, 0::bigint AS player_count, created_at, expires_at, code_hash, vip, mode, second_trump
         FROM durak_lobby_rooms WHERE room_id = $1 FOR UPDATE`, [roomId]);
      const row = locked.rows[0];
      // за идущий стол тоже можно сесть: новичок ждёт следующей партии
      const open = row && (row.status === "active" || (row.status === "waiting" && toTime(row.expires_at) > this.now()));
      if (!row || !open) {
        if (row?.status === "waiting") await client.query("UPDATE durak_lobby_rooms SET status = 'expired', updated_at = NOW() WHERE room_id = $1", [roomId]);
        await client.query("COMMIT");
        return null;
      }
      const currentSeats = await client.query<{ player_count: string }>("SELECT COUNT(*)::bigint AS player_count FROM durak_lobby_seats WHERE room_id = $1", [roomId]);
      const count = Number(currentSeats.rows[0]?.player_count ?? 0);
      row.player_count = count;
      const existing = await client.query("SELECT 1 FROM durak_lobby_seats WHERE room_id = $1 AND user_id = $2", [roomId, userId]);
      if (existing.rows.length === 0) {
        if (count >= row.capacity) { await client.query("COMMIT"); return null; }
        await client.query("INSERT INTO durak_lobby_seats (room_id, seat_number, user_id) VALUES ($1, $2, $3)", [roomId, count + 1, userId]);
        await client.query("UPDATE durak_lobby_rooms SET updated_at = NOW() WHERE room_id = $1", [roomId]);
        row.player_count = count + 1;
      }
      await client.query("COMMIT");
      return mapRoom(row);
    } catch (error) { await client.query("ROLLBACK"); throw error; }
    finally { client.release(); }
  }
}
