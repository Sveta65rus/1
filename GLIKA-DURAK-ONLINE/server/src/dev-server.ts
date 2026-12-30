import type { IncomingMessage } from "node:http";
import { createInitialDeal } from "./game/engine/deal.js";
import { createGameState } from "./game/engine/state.js";
import { createDurakRuntime } from "./runtime.js";

const databaseUrl = process.env.DATABASE_URL
  ?? "postgresql://durak_dev:local_dev_only_change_me@127.0.0.1:55432/glika_durak";
const host = "127.0.0.1";
const port = Number(process.env.DURAK_PORT ?? 8787);
const roomId = "demo-room";
const demoPlayers = new Set(["demo-player-1", "demo-player-2"]);

if (!Number.isInteger(port) || port < 1 || port > 65_535) {
  throw new RangeError("DURAK_PORT must be a valid TCP port");
}

function authenticate(request: IncomingMessage): { userId: string } | null {
  const token = new URL(request.url ?? "/", "http://127.0.0.1").searchParams.get("token");
  if (token === "Bearer demo-player-1") return { userId: "demo-player-1" };
  if (token === "Bearer demo-player-2") return { userId: "demo-player-2" };
  return null;
}

const runtime = await createDurakRuntime({
  databaseUrl,
  turnTimeoutMs: 60_000,
  gateway: {
    authenticate: async (request) => authenticate(request),
    getRoomPolicy: async (requestedRoomId) => requestedRoomId === roomId
      ? { visibility: "public", mode: "throw-in", capacity: 2 }
      : null,
    verifyPassword: () => false,
    allowedOrigins: ["http://127.0.0.1:5173", "http://localhost:5173"],
  },
});

try {
  const initialDeal = createInitialDeal([...demoPlayers]);
  const initialState = createGameState(initialDeal, {
    mode: "throw-in",
    attackerId: "demo-player-1",
    defenderId: "demo-player-2",
  });
  try {
    await runtime.coordinator.createRoom(roomId, initialState);
    process.stdout.write("Created demo room: demo-room\n");
  } catch (error) {
    const existing = await runtime.pool.query(
      "SELECT room_id FROM durak_rooms WHERE room_id = $1",
      [roomId],
    );
    if (existing.rowCount !== 1) throw error;
    process.stdout.write("Reusing existing demo room: demo-room\n");
  }

  runtime.server.listen(port, host, () => {
    process.stdout.write([
      "GLIKA Durak local demo is ready.",
      `HTTP: http://${host}:${port}/health`,
      `WebSocket: ws://${host}:${port}/ws`,
      `Room: ${roomId}`,
      "Player 1 token: Bearer demo-player-1",
      "Player 2 token: Bearer demo-player-2",
      "Bound to 127.0.0.1 only; do not expose this demo server publicly.",
      "",
    ].join("\n"));
  });
} catch (error) {
  await runtime.close();
  throw error;
}

let stopping = false;
async function shutdown(): Promise<void> {
  if (stopping) return;
  stopping = true;
  await runtime.close();
  process.exit(0);
}
process.once("SIGINT", () => void shutdown());
process.once("SIGTERM", () => void shutdown());
