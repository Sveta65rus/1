import { describe, expect, it, vi } from "vitest";
import { createGameState } from "../../src/game/engine/state.js";
import type { InitialDeal } from "../../src/game/engine/types.js";
import {
  PostgresDurakStore,
  type PgClient,
  type PgPool,
  type PgQueryResult,
} from "../../src/rooms/postgres-durak-store.js";

const card = (id: string, suit: "hearts" | "diamonds" | "clubs" | "spades", rank: 6 | 7) => ({ id, suit, rank });
const state = createGameState({
  players: [
    { playerId: "player-a", hand: [card("a6", "hearts", 6)] },
    { playerId: "player-b", hand: [card("b7", "clubs", 7)] },
  ],
  drawPile: [],
  trumpCard: card("trump", "spades", 6),
  trumpSuit: "spades",
} satisfies InitialDeal, {
  mode: "throw-in",
  attackerId: "player-a",
  defenderId: "player-b",
});

class SnapshotClient implements PgClient {
  readonly statements: string[] = [];
  released = false;
  constructor(private readonly roomState: typeof state) {}

  async query<Row = Record<string, unknown>>(sql: string): Promise<PgQueryResult<Row>> {
    this.statements.push(sql);
    if (sql.startsWith("SELECT room_id, version, state, updated_at FROM durak_rooms")) {
      return {
        rows: [{
          room_id: "room-1",
          version: 12,
          state: this.roomState,
          updated_at: new Date("2026-12-30T12:00:00.000Z"),
        }] as Row[],
        rowCount: 1,
      };
    }
    if (sql.includes("FROM durak_turn_deadlines")) {
      return {
        rows: [{
          room_id: "room-1",
          player_id: "player-b",
          state_version: 12,
          timeout_id: "timeout-12",
          deadline_at: new Date("2026-12-30T12:01:00.000Z"),
          claimed_until: null,
        }] as Row[],
        rowCount: 1,
      };
    }
    return { rows: [], rowCount: 0 };
  }

  release(): void { this.released = true; }
}

describe("PostgresDurakStore reconnect", () => {
  it("returns a consistent private view and the persisted turn deadline", async () => {
    const client = new SnapshotClient(state);
    const pool = {
      connect: async () => client,
      query: vi.fn(),
    } as unknown as PgPool;
    const store = new PostgresDurakStore(pool);

    const snapshot = await store.getReconnectSnapshot("room-1", "player-a");

    expect(snapshot?.room.version).toBe(12);
    expect(snapshot?.view.you.hand.map((entry) => entry.id)).toEqual(["a6"]);
    expect(snapshot?.view.players[1]).not.toHaveProperty("hand");
    expect(snapshot?.view).not.toHaveProperty("drawPile");
    expect(snapshot?.deadline?.timeoutId).toBe("timeout-12");
    expect(client.statements[0]).toContain("REPEATABLE READ");
    expect(client.statements.at(-1)).toBe("COMMIT");
    expect(client.released).toBe(true);
  });

  it("rejects a reconnect attempt by a player outside the room", async () => {
    const client = new SnapshotClient(state);
    const pool = { connect: async () => client, query: vi.fn() } as unknown as PgPool;
    const store = new PostgresDurakStore(pool);

    await expect(store.getReconnectSnapshot("room-1", "intruder"))
      .rejects.toThrow("Player is not a member of this room");
    expect(client.statements.at(-1)).toBe("ROLLBACK");
    expect(client.released).toBe(true);
  });
});
