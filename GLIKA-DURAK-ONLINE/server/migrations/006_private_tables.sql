-- A private table asks newcomers for a four-digit code; only its keyed hash is stored.
ALTER TABLE durak_lobby_rooms ADD COLUMN IF NOT EXISTS code_hash TEXT;
