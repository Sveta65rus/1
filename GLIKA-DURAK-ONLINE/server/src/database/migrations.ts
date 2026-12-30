import { readdir, readFile } from "node:fs/promises";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import type { Pool } from "pg";

const MIGRATIONS_DIRECTORY = join(dirname(fileURLToPath(import.meta.url)), "../../migrations");
const MIGRATION_LOCK_KEY = 71_304_202_612;

export interface MigrationResult {
  readonly applied: readonly string[];
  readonly skipped: readonly string[];
}

/**
 * Apply ordered SQL migrations under a PostgreSQL advisory lock.
 * Each migration and its tracking row commit atomically.
 */
export async function runDurakMigrations(pool: Pool): Promise<MigrationResult> {
  const client = await pool.connect();
  const applied: string[] = [];
  const skipped: string[] = [];
  let lockAcquired = false;

  try {
    await client.query("SELECT pg_advisory_lock($1)", [MIGRATION_LOCK_KEY]);
    lockAcquired = true;
    await client.query(`
      CREATE TABLE IF NOT EXISTS durak_schema_migrations (
        migration_name TEXT PRIMARY KEY,
        applied_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
      )
    `);

    const files = (await readdir(MIGRATIONS_DIRECTORY))
      .filter((name) => /^\\d+_[a-z0-9_]+\\.sql$/.test(name))
      .sort();

    for (const migrationName of files) {
      const existing = await client.query(
        "SELECT migration_name FROM durak_schema_migrations WHERE migration_name = $1",
        [migrationName],
      );
      if (existing.rowCount) {
        skipped.push(migrationName);
        continue;
      }

      const sql = await readFile(join(MIGRATIONS_DIRECTORY, migrationName), "utf8");
      await client.query("BEGIN");
      try {
        await client.query(sql);
        await client.query(
          "INSERT INTO durak_schema_migrations (migration_name) VALUES ($1)",
          [migrationName],
        );
        await client.query("COMMIT");
        applied.push(migrationName);
      } catch (error) {
        await client.query("ROLLBACK");
        throw new Error(`Migration ${migrationName} failed`, { cause: error });
      }
    }

    return { applied, skipped };
  } finally {
    if (lockAcquired) {
      await client.query("SELECT pg_advisory_unlock($1)", [MIGRATION_LOCK_KEY]);
    }
    client.release();
  }
}
