-- Heartbeat of a seated player while the table is still waiting.
ALTER TABLE durak_lobby_seats ADD COLUMN IF NOT EXISTS last_seen TIMESTAMPTZ NOT NULL DEFAULT NOW();
