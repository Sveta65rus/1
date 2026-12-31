import { createHash, randomBytes } from "node:crypto";
import type { PgPool } from "./postgres-durak-store.js";

// Crockford base32: no I, L, O or U, so a code can be copied by hand.
const ALPHABET = "0123456789ABCDEFGHJKMNPQRSTVWXYZ";
const KEY_LENGTH = 20;

export interface Profile { readonly name: string; readonly games: number; readonly losses: number; readonly butterflies: number; }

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
      "SELECT name, games, losses, butterflies FROM durak_profiles WHERE user_id = $1", [userId]);
    return result.rows[0] ?? null;
  }

  /** Creates the profile on the first visit (returning its key, once); a non-empty name renames it. */
  async save(userId: string, name: string): Promise<Profile & { readonly key?: string }> {
    const key = createProfileKey();
    const created = await this.pool.query<Profile>(
      `INSERT INTO durak_profiles (user_id, key_hash, name) VALUES ($1, $2, $3)
       ON CONFLICT (user_id) DO NOTHING RETURNING name, games, losses, butterflies`,
      [userId, hashProfileKey(key), name]);
    if (created.rows[0]) return { ...created.rows[0], key };
    const renamed = await this.pool.query<Profile>(
      `UPDATE durak_profiles SET name = COALESCE(NULLIF($2, ''), name), updated_at = NOW()
       WHERE user_id = $1 RETURNING name, games, losses, butterflies`,
      [userId, name]);
    return renamed.rows[0]!;
  }

  /** Burns a pass; false if it was already used. */
  async usePass(nonce: string, expiresAt: number): Promise<boolean> {
    await this.pool.query("DELETE FROM durak_vip_passes WHERE expires_at < NOW()");
    const result = await this.pool.query(
      "INSERT INTO durak_vip_passes (nonce, expires_at) VALUES ($1, to_timestamp($2 / 1000.0)) ON CONFLICT DO NOTHING",
      [nonce, expiresAt]);
    return result.rowCount === 1;
  }

  /** One subscription opens VIP for one profile at a time: linking a new one takes it from the old. */
  async linkSubscription(userId: string, subject: string): Promise<void> {
    await this.pool.query("UPDATE durak_profiles SET vip_subject = NULL WHERE vip_subject = $1 AND user_id <> $2", [subject, userId]);
    await this.pool.query("UPDATE durak_profiles SET vip_subject = $2 WHERE user_id = $1", [userId, subject]);
  }

  async getSubscription(userId: string): Promise<string | null> {
    const result = await this.pool.query<{ vip_subject: string | null }>(
      "SELECT vip_subject FROM durak_profiles WHERE user_id = $1", [userId]);
    return result.rows[0]?.vip_subject ?? null;
  }

  /** Takes the price if the player has it; returns what is left, or null if not. */
  async spend(userId: string, price: number): Promise<number | null> {
    const result = await this.pool.query<{ butterflies: number }>(
      `UPDATE durak_profiles SET butterflies = butterflies - $2
       WHERE user_id = $1 AND butterflies >= $2 RETURNING butterflies`,
      [userId, price]);
    return result.rows[0]?.butterflies ?? null;
  }

  async remove(userId: string): Promise<void> {
    await this.pool.query("DELETE FROM durak_profiles WHERE user_id = $1", [userId]);
  }
}
