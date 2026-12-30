import { Pool } from "pg";
import { runDurakMigrations } from "./migrations.js";

const connectionString = process.env.DATABASE_URL;
if (!connectionString) {
  throw new Error("DATABASE_URL is required to run Durak database migrations");
}

const pool = new Pool({
  connectionString,
  max: 1,
  connectionTimeoutMillis: 5_000,
  idleTimeoutMillis: 5_000,
  statement_timeout: 30_000,
});

try {
  const result = await runDurakMigrations(pool);
  for (const name of result.applied) process.stdout.write(`APPLIED ${name}\n`);
  for (const name of result.skipped) process.stdout.write(`SKIPPED ${name}\n`);
  process.stdout.write(`Migrations complete: ${result.applied.length} applied, ${result.skipped.length} already current.\n`);
} finally {
  await pool.end();
}
