-- Durable room snapshots, command idempotency and append-only game events.
-- Apply after 001_turn_deadlines.sql.
CREATE TABLE IF NOT EXISTS durak_rooms (
  room_id TEXT PRIMARY KEY,
  version BIGINT NOT NULL DEFAULT 0 CHECK (version >= 0),
  state JSONB NOT NULL,
  status TEXT NOT NULL CHECK (status IN ('active', 'finished', 'archived')),
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS durak_rooms_active_updated_idx
  ON durak_rooms (updated_at) WHERE status = 'active';

CREATE TABLE IF NOT EXISTS durak_commands (
  room_id TEXT NOT NULL REFERENCES durak_rooms(room_id) ON DELETE CASCADE,
  command_id TEXT NOT NULL,
  committed_version BIGINT NOT NULL CHECK (committed_version > 0),
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  PRIMARY KEY (room_id, command_id)
);

CREATE TABLE IF NOT EXISTS durak_room_events (
  sequence BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  room_id TEXT NOT NULL REFERENCES durak_rooms(room_id) ON DELETE CASCADE,
  command_id TEXT NOT NULL,
  version BIGINT NOT NULL CHECK (version > 0),
  events JSONB NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  UNIQUE (room_id, command_id),
  UNIQUE (room_id, version),
  FOREIGN KEY (room_id, command_id)
    REFERENCES durak_commands(room_id, command_id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS durak_room_events_replay_idx
  ON durak_room_events (room_id, sequence);

-- Room transitions must lock the room row, verify expected version, then
-- update snapshot + insert command + insert event + update/delete deadline
-- in one transaction. Reconnect reads the stored snapshot and projects only
-- the authenticated player's hand. Never return the raw JSON state to clients.
