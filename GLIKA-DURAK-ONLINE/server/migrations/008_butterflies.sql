-- Butterflies: the in-game currency. Every new profile starts with 200.
ALTER TABLE durak_profiles ADD COLUMN IF NOT EXISTS butterflies INTEGER NOT NULL DEFAULT 200;
ALTER TABLE durak_profiles ALTER COLUMN name SET DEFAULT '';
