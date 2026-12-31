import { Pool, type PoolConfig } from "pg";
import { runDurakMigrations } from "./database/migrations.js";
import { DurakRoomCoordinator, type DurakRoomCoordinatorOptions } from "./rooms/durak-room-coordinator.js";
import { createDurakGateway, recoverStartingLobbyRooms, type DurakGatewayOptions } from "./rooms/durak-gateway.js";
import { PostgresDurakStore, type PgPool } from "./rooms/postgres-durak-store.js";
import { PostgresDurakLobbyStore } from "./rooms/durak-lobby-store.js";
import { PostgresProfileStore } from "./rooms/profile-store.js";

export interface DurakRuntimeOptions {
  readonly databaseUrl: string;
  readonly turnTimeoutMs: number;
  /** Host-provided trusted identity, room policy and VPN entitlement adapters. */
  readonly gateway: Omit<DurakGatewayOptions, "coordinator">;
  readonly pool?: Omit<PoolConfig, "connectionString">;
  readonly coordinator?: Omit<DurakRoomCoordinatorOptions, "turnTimeoutMs">;
}

export interface DurakRuntime {
  readonly server: ReturnType<typeof createDurakGateway>["server"];
  readonly webSockets: ReturnType<typeof createDurakGateway>["webSockets"];
  readonly coordinator: DurakRoomCoordinator;
  readonly pool: Pool;
  close(): Promise<void>;
}

/**
 * Compose the real PostgreSQL pool, migrations, durable store, room coordinator,
 * deadline recovery and authenticated WebSocket gateway.
 *
 * The caller must inject trusted GLIKA authentication/VPN adapters and decide
 * where/how to listen. No insecure development identity fallback is provided.
 */
export async function createDurakRuntime(options: DurakRuntimeOptions): Promise<DurakRuntime> {
  if (!options.databaseUrl.trim()) throw new Error("databaseUrl is required");

  const pool = new Pool({
    ...(options.pool ?? {}),
    connectionString: options.databaseUrl,
    application_name: "glika-durak-online",
  });

  try {
    await pool.query("SELECT 1");
    await runDurakMigrations(pool);

    const store = new PostgresDurakStore(pool as unknown as PgPool);
    const lobbyStore = new PostgresDurakLobbyStore(pool as unknown as PgPool);
    const coordinator = new DurakRoomCoordinator(store, {
      turnTimeoutMs: options.turnTimeoutMs,
      ...options.coordinator,
    });
    const gateway = createDurakGateway({
      ...options.gateway,
      coordinator,
      lobbyStore,
      profileStore: new PostgresProfileStore(pool as unknown as PgPool),
    });

    await recoverStartingLobbyRooms(lobbyStore, coordinator);
    await coordinator.start();

    let closing: Promise<void> | null = null;
    return {
      server: gateway.server,
      webSockets: gateway.webSockets,
      coordinator,
      pool,
      close: () => {
        if (!closing) {
          closing = (async () => {
            coordinator.stop();
            try {
              await gateway.close();
            } finally {
              await pool.end();
            }
          })();
        }
        return closing;
      },
    };
  } catch (error) {
    await pool.end();
    throw error;
  }
}
