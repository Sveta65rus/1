import { afterEach, describe, expect, it } from "vitest";
import { createGameState, type GameEvent, type GameState } from "../../src/game/engine/state.js";
import type { InitialDeal } from "../../src/game/engine/types.js";
import {
  DurakRoomCoordinator,
  type DurakRoomPersistence,
} from "../../src/rooms/durak-room-coordinator.js";
import type {
  CommitResult,
  DurableRoom,
  PersistedRoomEvent,
} from "../../src/rooms/postgres-durak-store.js";
import type { TurnDeadline, TurnDeadlineRepository } from "../../src/rooms/turn-clock.js";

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

class MemoryDurakStore implements DurakRoomPersistence {
  readonly rooms = new Map<string, DurableRoom>();
  readonly deadlines = new Map<string, TurnDeadline>();
  readonly commands = new Set<string>();
  readonly events: PersistedRoomEvent[] = [];
  private sequence = 0;

  async createRoom(roomId: string, state: GameState, deadline: TurnDeadline | null = null): Promise<DurableRoom> {
    const room = { roomId, version: 0, state, updatedAt: 1_000 };
    this.rooms.set(roomId, room);
    if (deadline) this.deadlines.set(roomId, deadline);
    return room;
  }
  async loadRoom(roomId: string): Promise<DurableRoom | null> { return this.rooms.get(roomId) ?? null; }
  async getDeadline(roomId: string): Promise<TurnDeadline | null> { return this.deadlines.get(roomId) ?? null; }

  async commitTransition(input: {
    roomId: string; commandId: string; expectedVersion: number; nextState: GameState;
    events: readonly GameEvent[]; deadline?: TurnDeadline | null;
  }): Promise<CommitResult> {
    const room = this.rooms.get(input.roomId);
    if (!room) return { status: "version-conflict", current: null };
    const commandKey = input.roomId + ":" + input.commandId;
    if (this.commands.has(commandKey)) return { status: "duplicate", room };
    if (room.version !== input.expectedVersion) return { status: "version-conflict", current: room };
    const next = { ...room, version: room.version + 1, state: input.nextState, updatedAt: 1_001 };
    this.rooms.set(input.roomId, next);
    this.commands.add(commandKey);
    this.events.push({
      sequence: ++this.sequence, commandId: input.commandId, version: next.version,
      events: input.events, createdAt: 1_001,
    });
    if (input.deadline === null) this.deadlines.delete(input.roomId);
    else if (input.deadline) this.deadlines.set(input.roomId, input.deadline);
    return { status: "committed", room: next };
  }

  async getReconnectSnapshot(roomId: string, playerId: string) {
    const room = this.rooms.get(roomId);
    if (!room) return null;
    const player = room.state.players.find((entry) => entry.id === playerId);
    if (!player) throw new Error("Player is not a member of this room");
    const { toPlayerView } = await import("../../src/game/engine/state.js");
    return { room, view: toPlayerView(room.state, playerId), deadline: this.deadlines.get(roomId) ?? null };
  }

  async setPlayerConnected(roomId: string, playerId: string, connected: boolean, commandId: string): Promise<CommitResult> {
    const room = this.rooms.get(roomId);
    if (!room) return { status: "version-conflict", current: null };
    if (!room.state.players.some((player) => player.id === playerId)) throw new Error("Player is not a member");
    const deadline = this.deadlines.get(roomId);
    const nextState = {
      ...room.state,
      players: room.state.players.map((player) => player.id === playerId ? { ...player, connected } : player),
    };
    return this.commitTransition({
      roomId, commandId, expectedVersion: room.version, nextState, events: [],
      deadline: deadline ? { ...deadline, stateVersion: room.version + 1, leaseUntil: null } : null,
    });
  }

  async reconnectPlayer(roomId: string, playerId: string, commandId: string) {
    const room = this.rooms.get(roomId);
    if (!room) return { commit: { status: "version-conflict", current: null } as CommitResult, snapshot: null };
    const deadline = this.deadlines.get(roomId);
    const nextState = {
      ...room.state,
      players: room.state.players.map((player) => player.id === playerId ? { ...player, connected: true } : player),
    };
    const commit = await this.commitTransition({
      roomId, commandId, expectedVersion: room.version, nextState, events: [],
      deadline: deadline ? { ...deadline, stateVersion: room.version + 1, leaseUntil: null } : null,
    });
    return { commit, snapshot: commit.status === "version-conflict" ? null : await this.getReconnectSnapshot(roomId, playerId) };
  }

  async save(deadline: TurnDeadline): Promise<void> { this.deadlines.set(deadline.roomId, deadline); }
  async remove(roomId: string, timeoutId: string): Promise<boolean> {
    if (this.deadlines.get(roomId)?.timeoutId !== timeoutId) return false;
    this.deadlines.delete(roomId); return true;
  }
  async listPending(): Promise<readonly TurnDeadline[]> { return [...this.deadlines.values()]; }
  async claimDue(deadline: TurnDeadline, now: number, leaseUntil: number): Promise<boolean> {
    const current = this.deadlines.get(deadline.roomId);
    if (!current || current.timeoutId !== deadline.timeoutId || current.stateVersion !== deadline.stateVersion ||
        current.deadlineAt > now || (current.leaseUntil ?? 0) > now) return false;
    this.deadlines.set(deadline.roomId, { ...current, leaseUntil });
    return true;
  }
  async complete(deadline: TurnDeadline): Promise<void> {
    if (this.deadlines.get(deadline.roomId)?.timeoutId === deadline.timeoutId) this.deadlines.delete(deadline.roomId);
  }
  async release(deadline: TurnDeadline): Promise<void> {
    if (this.deadlines.get(deadline.roomId)?.timeoutId === deadline.timeoutId) {
      this.deadlines.set(deadline.roomId, { ...deadline, leaseUntil: null });
    }
  }
}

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
});
