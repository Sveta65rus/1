import { afterEach, describe, expect, it } from "vitest";
import { createGameState, type GameState } from "../../src/game/engine/state.js";
import type { InitialDeal } from "../../src/game/engine/types.js";
import { DurakRoomCoordinator } from "../../src/rooms/durak-room-coordinator.js";
import { MemoryDurakStore } from "../helpers/memory-store.js";

const card = (id: string, suit: "hearts" | "diamonds" | "clubs" | "spades", rank: 6 | 7 | 8) => ({ id, suit, rank });
const initialState = (): GameState => createGameState({
  players: [
    { playerId: "a", hand: [card("a6", "hearts", 6), card("a8", "clubs", 8)] },
    { playerId: "b", hand: [card("b7", "hearts", 7), card("b8", "clubs", 8)] },
    { playerId: "c", hand: [card("c6", "diamonds", 6), card("c7", "diamonds", 7)] },
  ],
  drawPile: [card("draw1", "clubs", 7), card("draw2", "spades", 8)],
  trumpCard: card("trump", "spades", 6),
  trumpSuit: "spades",
} satisfies InitialDeal, { mode: "throw-in", attackerId: "a", defenderId: "b" });

const coordinators: DurakRoomCoordinator[] = [];
afterEach(() => { for (const coordinator of coordinators.splice(0)) coordinator.stop(); });

function setup() {
  const store = new MemoryDurakStore();
  let id = 0;
  const coordinator = new DurakRoomCoordinator(store, {
    turnTimeoutMs: 60_000,
    now: () => 1_000,
    createTimeoutId: () => "deadline-" + (++id),
  });
  coordinators.push(coordinator);
  return { store, coordinator };
}

describe("DurakRoomCoordinator", () => {
  it("creates a room with an atomic initial deadline and routes player actions through the engine", async () => {
    const { store, coordinator } = setup();
    await coordinator.createRoom("room-1", initialState());
    expect(store.deadlines.get("room-1")?.playerId).toBe("a");
    expect(store.deadlines.get("room-1")?.stateVersion).toBe(0);

    const result = await coordinator.submitAction({
      roomId: "room-1", playerId: "a", commandId: "attack-1", expectedVersion: 0,
      action: { type: "attack", cardId: "a6" },
    });

    expect(result.status).toBe("committed");
    if (result.status !== "committed") return;
    expect(result.roomVersion).toBe(1);
    expect(result.view.phase).toBe("defense");
    expect(store.deadlines.get("room-1")?.playerId).toBe("b");
    expect(store.deadlines.get("room-1")?.stateVersion).toBe(1);
  });

  it("automatically takes and resolves the round when the defender times out", async () => {
    const { store, coordinator } = setup();
    await coordinator.createRoom("room-1", initialState());
    await coordinator.submitAction({
      roomId: "room-1", playerId: "a", commandId: "attack-1", expectedVersion: 0,
      action: { type: "attack", cardId: "a6" },
    });
    const defenderDeadline = store.deadlines.get("room-1")!;

    await coordinator.handleTimeout(defenderDeadline);

    const room = store.rooms.get("room-1")!;
    expect(room.version).toBe(2);
    expect(room.state.phase).toBe("attack");
    expect(room.state.attackerId).toBe("c");
    expect(room.state.players.find((player) => player.id === "b")?.hand.map((entry) => entry.id))
      .toContain("a6");
    expect(store.events[1]?.events.map((event) => event.type)).toContain("turn-timed-out");
    expect(store.deadlines.get("room-1")?.playerId).toBe("c");
  });

  it("ignores an old timeout if the defender's action committed first", async () => {
    const { store, coordinator } = setup();
    await coordinator.createRoom("room-1", initialState());
    await coordinator.submitAction({
      roomId: "room-1", playerId: "a", commandId: "attack-1", expectedVersion: 0,
      action: { type: "attack", cardId: "a6" },
    });
    const staleDeadline = store.deadlines.get("room-1")!;

    await coordinator.submitAction({
      roomId: "room-1", playerId: "b", commandId: "defend-1", expectedVersion: 1,
      action: { type: "defend", pairIndex: 0, cardId: "b7" },
    });
    await coordinator.handleTimeout(staleDeadline);

    const room = store.rooms.get("room-1")!;
    expect(room.version).toBe(2);
    expect(room.state.phase).toBe("defense");
    expect(room.state.table[0]?.defense?.id).toBe("b7");
    expect(store.deadlines.get("room-1")?.timeoutId).not.toBe(staleDeadline.timeoutId);
  });

  it("returns duplicate for a retried command after its first response was lost", async () => {
    const { coordinator } = setup();
    await coordinator.createRoom("room-1", initialState());
    const command = {
      roomId: "room-1", playerId: "a", commandId: "attack-idempotent", expectedVersion: 0,
      action: { type: "attack" as const, cardId: "a6" },
    };
    expect((await coordinator.submitAction(command)).status).toBe("committed");
    expect((await coordinator.submitAction(command)).status).toBe("duplicate");
  });

  it("preserves the deadline while reconnecting and returns only a private player view", async () => {
    const { store, coordinator } = setup();
    await coordinator.createRoom("room-1", initialState());
    const original = store.deadlines.get("room-1")!;
    const result = await coordinator.reconnect("room-1", "a", "reconnect-a");

    expect(result.status).toBe("committed");
    expect(result.deadline?.timeoutId).toBe(original.timeoutId);
    expect(result.deadline?.deadlineAt).toBe(original.deadlineAt);
    expect(result.deadline?.stateVersion).toBe(1);
    expect(result.view?.players[1]).not.toHaveProperty("hand");
  });

  it("gives the deadline to the attacker once everything is beaten", async () => {
    const { store, coordinator } = setup();
    await coordinator.createRoom("room-1", initialState());
    await coordinator.submitAction({
      roomId: "room-1", playerId: "a", commandId: "attack", expectedVersion: 0,
      action: { type: "attack", cardId: "a6" },
    });
    await coordinator.submitAction({
      roomId: "room-1", playerId: "b", commandId: "defend", expectedVersion: 1,
      action: { type: "defend", pairIndex: 0, cardId: "b7" },
    });
    expect(store.deadlines.get("room-1")?.playerId).toBe("a");
  });
});
