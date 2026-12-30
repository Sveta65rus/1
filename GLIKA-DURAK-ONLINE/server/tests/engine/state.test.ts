import { describe, expect, it } from "vitest";
import { applyAction, createGameState, toPlayerView } from "../../src/game/engine/state.js";
import type { Card, InitialDeal } from "../../src/game/engine/types.js";

const card = (id: string, suit: Card["suit"], rank: Card["rank"]): Card => ({ id, suit, rank });
const deal: InitialDeal = {
  players: [
    { playerId: "a", hand: [card("a6", "hearts", 6), card("a7", "clubs", 7)] },
    { playerId: "b", hand: [card("b7", "hearts", 7), card("b8", "spades", 8)] },
    { playerId: "c", hand: [card("c6", "diamonds", 6)] },
  ],
  drawPile: [card("draw", "clubs", 10)],
  trumpCard: card("trump", "spades", 6),
  trumpSuit: "spades",
};

const start = () => createGameState(deal, {
  mode: "throw-in",
  attackerId: "a",
  defenderId: "b",
});

describe("authoritative game state", () => {
  it("starts an attack and removes the card from the attacker's hand", () => {
    const initial = start();
    const result = applyAction(initial, "a", { type: "attack", cardId: "a6" });
    expect(result.state.phase).toBe("defense");
    expect(result.state.table).toEqual([{ attack: deal.players[0]!.hand[0] }]);
    expect(result.state.players[0]!.hand.map((entry) => entry.id)).toEqual(["a7"]);
    expect(initial.players[0]!.hand).toHaveLength(2);
    expect(result.events[0]?.type).toBe("card-attacked");
  });

  it("rejects a wrong actor and a card not owned by the actor", () => {
    expect(() => applyAction(start(), "b", { type: "attack", cardId: "b7" })).toThrow();
    expect(() => applyAction(start(), "a", { type: "attack", cardId: "b7" })).toThrow();
  });

  it("allows legal defense and rejects an invalid defense", () => {
    const attacked = applyAction(start(), "a", { type: "attack", cardId: "a6" }).state;
    expect(() => applyAction(attacked, "b", { type: "defend", pairIndex: 0, cardId: "b8" })).toThrow();
    const defended = applyAction(attacked, "b", { type: "defend", pairIndex: 0, cardId: "b7" });
    expect(defended.state.table[0]?.defense?.id).toBe("b7");
  });

  it("allows rank-matched throw-ins and enforces the defender hand-size cap", () => {
    const attacked = applyAction(start(), "a", { type: "attack", cardId: "a6" }).state;
    const thrown = applyAction(attacked, "c", { type: "throw-in", cardId: "c6" });
    expect(thrown.state.table).toHaveLength(2);
    expect(() => applyAction(thrown.state, "a", { type: "throw-in", cardId: "a7" })).toThrow();
  });

  it("moves taken cards into the defender's hand and enters resolution", () => {
    const attacked = applyAction(start(), "a", { type: "attack", cardId: "a6" }).state;
    const taken = applyAction(attacked, "b", { type: "take" });
    expect(taken.state.phase).toBe("round-resolution");
    expect(taken.state.players.find((player) => player.id === "b")?.hand.map((entry) => entry.id))
      .toContain("a6");
    expect(taken.state.table).toHaveLength(0);
  });

  it("discards a fully defended attack and rejects premature completion", () => {
    const attacked = applyAction(start(), "a", { type: "attack", cardId: "a6" }).state;
    expect(() => applyAction(attacked, "b", { type: "finish-attack" })).toThrow();
    const defended = applyAction(attacked, "b", { type: "defend", pairIndex: 0, cardId: "b7" }).state;
    const finished = applyAction(defended, "b", { type: "finish-attack" });
    expect(finished.state.phase).toBe("round-resolution");
    expect(finished.state.discardPile.map((entry) => entry.id)).toEqual(["a6", "b7"]);
  });

  it("exposes only the requesting player's hand", () => {
    const view = toPlayerView(start(), "a");
    expect(view.you.hand.map((entry) => entry.id)).toEqual(["a6", "a7"]);
    expect(view.players.map((player) => player.handCount)).toEqual([2, 2, 1]);
    expect(view).not.toHaveProperty("drawPile");
    expect(view.players[1]).not.toHaveProperty("hand");
  });

  it("rejects unknown players", () => {
    expect(() => toPlayerView(start(), "intruder")).toThrow();
    expect(() => applyAction(start(), "intruder", { type: "take" })).toThrow();
  });
});
