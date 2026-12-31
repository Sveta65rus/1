import { createDurakRuntime } from "./runtime.js";
import { httpSubscriptionCheck } from "./rooms/vip.js";

const databaseUrl = process.env.DATABASE_URL?.trim();
const guestSessionSecret = process.env.DURAK_GUEST_TOKEN_SECRET ?? "";
const host = process.env.DURAK_HOST ?? "127.0.0.1";
const port = Number(process.env.DURAK_PORT ?? 8787);
const allowedOrigins = (process.env.DURAK_ALLOWED_ORIGINS ?? "https://durak.glika.ru")
  .split(",")
  .map((origin) => origin.trim())
  .filter(Boolean);

const vipSecret = process.env.DURAK_VIP_SECRET ?? "";
const vipCheckUrl = process.env.DURAK_VIP_CHECK_URL ?? "";

if (!databaseUrl) throw new Error("DATABASE_URL is required");
if (guestSessionSecret.length < 32) {
  throw new Error("DURAK_GUEST_TOKEN_SECRET must contain at least 32 characters");
}
if (!Number.isInteger(port) || port < 1 || port > 65_535) {
  throw new RangeError("DURAK_PORT must be a valid TCP port");
}
if (allowedOrigins.length === 0) {
  throw new Error("DURAK_ALLOWED_ORIGINS must contain at least one browser origin");
}

const runtime = await createDurakRuntime({
  databaseUrl,
  turnTimeoutMs: Number(process.env.DURAK_TURN_TIMEOUT_MS ?? 15_000),
  gateway: {
    // Public rooms use short-lived, HMAC-signed guest identities.
    // GLIKA account/VPN adapters can be added without trusting browser IDs.
    authenticate: async () => null,
    getRoomPolicy: async () => null,
    verifyPassword: () => false,
    allowedOrigins,
    guestSessionSecret,
    // GlikaVIP stays closed until both settings are present.
    ...(vipSecret.length >= 32 && vipCheckUrl ? { vip: { secret: vipSecret, check: httpSubscriptionCheck(vipCheckUrl, vipSecret) } } : {}),
    guestSessionTtlMs: 60 * 60_000,
  },
});

let stopping = false;

async function shutdown(signal: string): Promise<void> {
  if (stopping) return;
  stopping = true;
  process.stdout.write(`Stopping GLIKA Durak server (${signal})…\\n`);
  await runtime.close();
}

try {
  await new Promise<void>((resolve, reject) => {
    runtime.server.once("error", reject);
    runtime.server.listen(port, host, () => {
      runtime.server.off("error", reject);
      resolve();
    });
  });
  process.stdout.write([
    "GLIKA DURAK ONLINE server is ready.",
    `HTTP: http://${host}:${port}/health`,
    `WebSocket: ws://${host}:${port}/ws`,
    `Allowed origins: ${allowedOrigins.join(", ")}`,
    "Guest sessions: enabled (signed, short-lived tokens).",
    "",
  ].join("\\n"));
} catch (error) {
  await runtime.close();
  throw error;
}

process.once("SIGINT", () => { void shutdown("SIGINT").then(() => process.exit(0)); });
process.once("SIGTERM", () => { void shutdown("SIGTERM").then(() => process.exit(0)); });
