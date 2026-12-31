-- Chinese Durak at GlikaVIP tables and its table options.
ALTER TABLE durak_lobby_rooms DROP CONSTRAINT IF EXISTS durak_lobby_rooms_mode_check;
ALTER TABLE durak_lobby_rooms ADD CONSTRAINT durak_lobby_rooms_mode_check CHECK (mode IN ('throw-in', 'transfer', 'chinese'));
ALTER TABLE durak_lobby_rooms ADD COLUMN IF NOT EXISTS chinese_packs SMALLINT NOT NULL DEFAULT 1 CHECK (chinese_packs BETWEEN 0 AND 2);
ALTER TABLE durak_lobby_rooms ADD COLUMN IF NOT EXISTS chinese_single BOOLEAN NOT NULL DEFAULT FALSE;
ALTER TABLE durak_lobby_rooms ADD COLUMN IF NOT EXISTS chinese_fast BOOLEAN NOT NULL DEFAULT FALSE;
