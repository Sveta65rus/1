import { describe, expect, it } from "vitest";
import { canBeat, canTransfer } from "../../src/game/engine/rules.js";
import type { Card } from "../../src/game/engine/types.js";

const card = (suit: Card["suit"], rank: Card["rank"]): Card => ({
  id: `${suit}-${rank}`,
  suit,
  rank,
});

describe("card rules", () => {
  it("beats with a higher card of the same suit", () => {
    expect(canBeat(card("hearts", 8), card("hearts", 9), "spades")).toBe(true);
    expect(canBeat(card("hearts", 9), card("hearts", 8), "spades")).toBe(false);
  });

  it("does not beat a non-trump with a lower off-suit non-trump", () => {
    expect(canBeat(card("hearts", 6), card("clubs", 14), "spades")).toBe(false);
  });

  it("beats any non-trump with a trump", () => {
    expect(canBeat(card("hearts", 14), card("spades", 6), "spades")).toBe(true);
  });

  it("requires a higher trump to beat a trump", () => {
    expect(canBeat(card("spades", 10), card("spades", 11), "spades")).toBe(true);
    expect(canBeat(card("spades", 10), card("spades", 14), "spades")).toBe(true);
    expect(canBeat(card("spades", 10), card("hearts", 14), "spades")).toBe(false);
  });

  it("allows transfer only by equal rank", () => {
    expect(canTransfer(card("hearts", 9), card("clubs", 9))).toBe(true);
    expect(canTransfer(card("hearts", 9), card("clubs", 10))).toBe(false);
  });
});
