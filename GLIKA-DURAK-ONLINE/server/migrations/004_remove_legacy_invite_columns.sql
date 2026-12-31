-- Upgrade databases that already recorded the former 003 migration.
-- The old schema required join_code and visibility on every lobby room row.
-- Remove the dependent partial index first, then the obsolete invite columns.
DROP INDEX IF EXISTS durak_lobby_public_waiting_idx;

ALTER TABLE durak_lobby_rooms
  DROP COLUMN IF EXISTS join_code,
  DROP COLUMN IF EXISTS visibility;

-- Recreate the public waiting index without invite visibility semantics.
CREATE INDEX IF NOT EXISTS durak_lobby_public_waiting_idx
  ON durak_lobby_rooms (created_at DESC)
  WHERE status = 'waiting';
