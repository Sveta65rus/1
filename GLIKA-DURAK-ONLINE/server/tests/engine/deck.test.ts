import { describe, expect, it } from "vitest";
import { createDeck, shuffleDeck } from "../../src/game/engine/deck.js";
import { createInitialDeal } from "../../src/game/engine/deal.js";
import type { RandomSource } from "../../src/game/engine/types.js";

const predictableRandom: RandomSource = {
  nextInt: (max) => max - 1,
};

describe("deck", () => {
  it("creates exactly 36 unique cards", () => {
    const deck = createDeck();
    expect(deck).toHaveLength(36);
    expect(new Set(deck.map((card) => card.id)).size).toBe(36);
  });

  it("shuffle preserves every card", () => {
    const deck = createDeck();
    const shuffled = shuffleDeck(deck, predictableRandom);
    expect(shuffled).toHaveLength(36);
    expect(new Set(shuffled.map((card) => card.id))).toEqual(
      new Set(deck.map((card) => card.id)),
    );
  });

  it("deals six cards per player and leaves trump at the bottom", () => {
    const deal = createInitialDeal(["p1", "p2", "p3"], predictableRandom);
    expect(deal.players.map((player) => player.hand)).toHaveLength(3);
    expect(deal.players.every((player) => player.hand.length === 6)).toBe(true);
    expect(deal.drawPile).toHaveLength(17);
    expect(deal.trumpSuit).toBe(deal.trumpCard.suit);
    const all = [
      ...deal.players.flatMap((player) => player.hand),
      ...deal.drawPile,
      deal.trumpCard,
    ];
    expect(all).toHaveLength(36);
    expect(new Set(all.map((card) => card.id)).size).toBe(36);
  });

  it("uses five cards each for six players, preserving a draw pile", () => {
    const deal = createInitialDeal(
      ["p1", "p2", "p3", "p4", "p5", "p6"],
      predictableRandom,
    );
    expect(deal.players.every((player) => player.hand.length === 5)).toBe(true);
    expect(deal.drawPile).toHaveLength(5);
  });

  it("rejects invalid table sizes and duplicate players", () => {
    expect(() => createInitialDeal(["p1"])).toThrow();
    expect(() => createInitialDeal(["p1", "p1"])).toThrow();
    expect(() => createInitialDeal(["1", "2", "3", "4", "5", "6", "7"])).toThrow();
  });
});
