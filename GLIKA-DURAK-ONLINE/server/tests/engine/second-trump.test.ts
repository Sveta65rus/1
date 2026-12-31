import { describe, expect, it } from "vitest";
import { createInitialDeal } from "../../src/game/engine/deal.js";
import { canBeat } from "../../src/game/engine/rules.js";
import { availableDrawCount, createGameState, resolveRound, toPlayerView, trumpSuits, type GameState } from "../../src/game/engine/state.js";

const card = (suit: "hearts" | "spades" | "clubs", rank: 6 | 7 | 14) => ({ id: `${suit}-${rank}`, suit, rank });

describe("second trump", () => {
  it("is taken from the draw pile, in another suit, and stays secret", () => {
    for (let i = 0; i < 100; i += 1) {
      const deal = createInitialDeal(["a", "b", "c"], undefined, { secondTrump: true });
      expect(deal.secondTrumpCard!.suit).not.toBe(deal.trumpSuit);
      const all = [...deal.players.flatMap((player) => player.hand), ...deal.drawPile, deal.trumpCard, deal.secondTrumpCard!];
      expect(new Set(all.map((item) => item.id)).size).toBe(36);
      const state = createGameState(deal, { mode: "throw-in", attackerId: "a", defenderId: "b" });
      expect(availableDrawCount(state)).toBe(18);
      expect(toPlayerView(state, "a").secondTrump).toEqual({});
      expect(trumpSuits(state)).toEqual([deal.trumpSuit]);
    }
    expect(createInitialDeal(["a", "b"]).secondTrumpCard).toBeUndefined();
  });

  it("is drawn after the main trump and then shown to everyone", () => {
    const hidden = card("hearts", 7);
    const base = createGameState(createInitialDeal(["a", "b"]), { mode: "throw-in", attackerId: "a", defenderId: "b" });
    const state: GameState = {
      ...base, phase: "round-resolution", drawPile: [], secondTrump: { card: hidden, revealed: false },
      players: [{ id: "a", connected: true, hand: base.players[0]!.hand.slice(0, 4) }, { id: "b", connected: true, hand: base.players[1]!.hand }],
    };
    const next = resolveRound(state).state;
    expect(next.players[0]!.hand.slice(-2)).toEqual([base.trumpCard, hidden]);
    expect(next.secondTrump).toEqual({ card: hidden, revealed: true });
    expect(toPlayerView(next, "b").secondTrump).toEqual({ card: hidden });
    expect(trumpSuits(next)).toEqual([base.trumpSuit, "hearts"]);
    expect(availableDrawCount(next)).toBe(0);
  });

  it("beats ordinary suits but not the other trump", () => {
    const trumps = ["spades", "hearts"] as const;
    expect(canBeat(card("clubs", 14), card("hearts", 6), trumps)).toBe(true);
    expect(canBeat(card("spades", 6), card("hearts", 14), trumps)).toBe(false);
    expect(canBeat(card("hearts", 6), card("hearts", 7), trumps)).toBe(true);
  });
});
