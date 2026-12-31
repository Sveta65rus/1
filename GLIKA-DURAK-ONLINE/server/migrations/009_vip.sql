-- GlikaVIP: tables for VPN subscribers with extra modes, and the link from a profile to its subscription.
ALTER TABLE durak_lobby_rooms ADD COLUMN IF NOT EXISTS vip BOOLEAN NOT NULL DEFAULT FALSE;
ALTER TABLE durak_lobby_rooms ADD COLUMN IF NOT EXISTS second_trump BOOLEAN NOT NULL DEFAULT FALSE;
ALTER TABLE durak_lobby_rooms DROP CONSTRAINT IF EXISTS durak_lobby_rooms_mode_check;
ALTER TABLE durak_lobby_rooms ADD CONSTRAINT durak_lobby_rooms_mode_check CHECK (mode IN ('throw-in', 'transfer'));
ALTER TABLE durak_profiles ADD COLUMN IF NOT EXISTS vip_subject TEXT UNIQUE;
CREATE TABLE IF NOT EXISTS durak_vip_passes (
  nonce TEXT PRIMARY KEY,
  expires_at TIMESTAMPTZ NOT NULL
);
