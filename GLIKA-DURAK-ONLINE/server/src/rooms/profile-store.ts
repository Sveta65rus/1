import { createHash, randomBytes } from "node:crypto";
import type { PgPool } from "./postgres-durak-store.js";

// Crockford base32: no I, L, O or U, so a code can be copied by hand.
const ALPHABET = "0123456789ABCDEFGHJKMNPQRSTVWXYZ";
const KEY_LENGTH = 20;

export interface Profile { readonly name: string; readonly games: number; readonly losses: number; }

export function createProfileKey(): string {
  return [...randomBytes(KEY_LENGTH)].map((byte) => ALPHABET[byte % 32]).join("").match(/.{4}/g)!.join("-");
}

/** Accepts any spacing and case; null if this cannot be a key. */
export function hashProfileKey(value: unknown): string | null {
  if (typeof value !== "string" || value.length > 64) return null;
  const key = value.toUpperCase().replace(/[\s-]/g, "").replace(/O/g, "0").replace(/[IL]/g, "1");
  if (key.length !== KEY_LENGTH || [...key].some((char) => !ALPHABET.includes(char))) return null;
  return createHash("sha256").update(key).digest("hex");
}

export class PostgresProfileStore {
  constructor(private readonly pool: PgPool) {}

  async findUserId(keyHash: string): Promise<string | null> {
    const result = await this.pool.query<{ user_id: string }>(
      "SELECT user_id FROM durak_profiles WHERE key_hash = $1", [keyHash]);
    return result.rows[0]?.user_id ?? null;
  }

  async get(userId: string): Promise<Profile | null> {
    const result = await this.pool.query<Profile>(
      "SELECT name, games, losses FROM durak_profiles WHERE user_id = $1", [userId]);
    return result.rows[0] ?? null;
  }

  /** Renames an existing profile, or creates one and returns its key, once. */
  async save(userId: string, name: string): Promise<Profile & { readonly key?: string }> {
    const key = createProfileKey();
    const created = await this.pool.query<Profile>(
      `INSERT INTO durak_profiles (user_id, key_hash, name) VALUES ($1, $2, $3)
       ON CONFLICT (user_id) DO NOTHING RETURNING name, games, losses`,
      [userId, hashProfileKey(key), name]);
    if (created.rows[0]) return { ...created.rows[0], key };
    const renamed = await this.pool.query<Profile>(
      "UPDATE durak_profiles SET name = $2, updated_at = NOW() WHERE user_id = $1 RETURNING name, games, losses",
      [userId, name]);
    return renamed.rows[0]!;
  }

  async remove(userId: string): Promise<void> {
    await this.pool.query("DELETE FROM durak_profiles WHERE user_id = $1", [userId]);
  }
}
