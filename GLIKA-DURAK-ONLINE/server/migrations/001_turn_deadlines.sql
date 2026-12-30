-- Durable server-side turn deadlines.
-- A single row per room represents the currently active turn deadline.
CREATE TABLE IF NOT EXISTS durak_turn_deadlines (
  room_id TEXT PRIMARY KEY,
  player_id TEXT NOT NULL,
  state_version BIGINT NOT NULL CHECK (state_version >= 0),
  timeout_id TEXT NOT NULL UNIQUE,
  deadline_at TIMESTAMPTZ NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS durak_turn_deadlines_due_idx
  ON durak_turn_deadlines (deadline_at);

-- Repository contract for an atomic due claim:
-- DELETE FROM durak_turn_deadlines
-- WHERE room_id = $1 AND timeout_id = $2 AND state_version = $3
--   AND player_id = $4 AND deadline_at <= $5
-- RETURNING room_id;
--
-- Production implementation must run the room-state version check and the
-- timeout transition in one transaction (or use an outbox/idempotency record).
-- A process-local setTimeout is only a wake-up mechanism, never the source of
-- truth for whether a turn has expired.
