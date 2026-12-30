-- Durable server-side turn deadlines.
-- A single row per room represents the currently active turn deadline.
CREATE TABLE IF NOT EXISTS durak_turn_deadlines (
  room_id TEXT PRIMARY KEY,
  player_id TEXT NOT NULL,
  state_version BIGINT NOT NULL CHECK (state_version >= 0),
  timeout_id TEXT NOT NULL UNIQUE,
  deadline_at TIMESTAMPTZ NOT NULL,
  claimed_until TIMESTAMPTZ NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS durak_turn_deadlines_due_idx
  ON durak_turn_deadlines (deadline_at);

-- Atomically acquire a short worker lease. Do not delete the row before the
-- game-state transition commits: a restarted process can recover an expired
-- lease and retry the same timeoutId.
-- UPDATE durak_turn_deadlines
-- SET claimed_until = $6
-- WHERE room_id = $1 AND timeout_id = $2 AND state_version = $3
--   AND player_id = $4 AND deadline_at <= $5
--   AND (claimed_until IS NULL OR claimed_until <= $5)
-- RETURNING room_id;
--
-- On successful timeout transition, delete conditionally by room_id,
-- timeout_id and state_version in the same transaction as the room-state
-- update (or use an outbox/idempotency record).
-- On a recoverable failure, set claimed_until = NULL conditionally by the
-- same identity fields. A lease left by a crashed process expires naturally.
--
-- The process-local setTimeout is only a wake-up mechanism, never the source
-- of truth for whether a turn has expired.
