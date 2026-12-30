-- Persistent public/invite lobby metadata and reserved seats.
-- Game snapshots remain in durak_rooms and are created only when a table starts.
CREATE TABLE IF NOT EXISTS durak_lobby_rooms (
  room_id TEXT PRIMARY KEY,
  join_code CHAR(6) NOT NULL UNIQUE,
  owner_user_id TEXT NOT NULL,
  mode TEXT NOT NULL CHECK (mode IN ('throw-in')),
  visibility TEXT NOT NULL CHECK (visibility IN ('public', 'invite')),
  capacity SMALLINT NOT NULL CHECK (capacity BETWEEN 2 AND 6),
  status TEXT NOT NULL DEFAULT 'waiting'
    CHECK (status IN ('waiting', 'starting', 'active', 'finished', 'expired', 'cancelled')),
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  expires_at TIMESTAMPTZ NOT NULL,
  CHECK (expires_at > created_at)
);

CREATE INDEX IF NOT EXISTS durak_lobby_public_waiting_idx
  ON durak_lobby_rooms (created_at DESC)
  WHERE visibility = 'public' AND status = 'waiting';

CREATE INDEX IF NOT EXISTS durak_lobby_expiry_idx
  ON durak_lobby_rooms (expires_at)
  WHERE status = 'waiting';

CREATE TABLE IF NOT EXISTS durak_lobby_seats (
  room_id TEXT NOT NULL REFERENCES durak_lobby_rooms(room_id) ON DELETE CASCADE,
  seat_number SMALLINT NOT NULL CHECK (seat_number BETWEEN 1 AND 6),
  user_id TEXT NOT NULL,
  joined_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  PRIMARY KEY (room_id, seat_number),
  UNIQUE (room_id, user_id)
);

CREATE INDEX IF NOT EXISTS durak_lobby_seats_user_idx
  ON durak_lobby_seats (user_id);

-- Seat reservations must run in a transaction that locks the parent lobby
-- row FOR UPDATE, verifies status/expiry/capacity, then inserts the seat.
-- The primary/unique constraints are the final defense against duplicate seats.
