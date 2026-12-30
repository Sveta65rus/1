import { describe, expect, it } from "vitest";
import { canAddAttack, canDefend, canTransferAttack, getTableRanks } from "../../src/game/engine/table.js";
import type { AttackPair } from "../../src/game/engine/table.js";
import type { Card } from "../../src/game/engine/types.js";

const c = (suit: Card["suit"], rank: Card["rank"]): Card => ({
  id: `${suit}-${rank}`, suit, rank,
});

const context = {
  trumpSuit: "spades" as const,
  defenderInitialHandSize: 3,
  maxPlayers: 4,
};

describe("table legality", () => {
  it("allows any first attack and caps attacks at defender's initial hand size", () => {
    expect(canAddAttack(c("hearts", 6), [], context)).toBe(true);
    const pairs: AttackPair[] = [
      { attack: c("hearts", 6) },
      { attack: c("clubs", 8) },
      { attack: c("diamonds", 10) },
    ];
    expect(canAddAttack(c("spades", 6), pairs, context)).toBe(false);
  });

  it("allows throw-ins only for ranks already visible on the table", () => {
    const pairs: AttackPair[] = [
      { attack: c("hearts", 6), defense: c("hearts", 7) },
      { attack: c("clubs", 9) },
    ];
    expect(getTableRanks(pairs)).toEqual(new Set([6, 7, 9]));
    expect(canAddAttack(c("spades", 7), pairs, context)).toBe(true);
    expect(canAddAttack(c("spades", 8), pairs, context)).toBe(false);
  });

  it("defends an open attack with a valid higher card or trump", () => {
    const open: AttackPair = { attack: c("hearts", 10) };
    expect(canDefend(open, c("hearts", 11), "spades")).toBe(true);
    expect(canDefend(open, c("spades", 6), "spades")).toBe(true);
    expect(canDefend(open, c("clubs", 14), "spades")).toBe(false);
  });

  it("does not allow defending an already covered attack", () => {
    const covered: AttackPair = {
      attack: c("hearts", 10),
      defense: c("hearts", 11),
    };
    expect(canDefend(covered, c("hearts", 14), "spades")).toBe(false);
  });

  it("allows transfer by same rank before defense if next defender can cover the table", () => {
    const open: AttackPair = { attack: c("hearts", 10) };
    expect(canTransferAttack(open, c("clubs", 10), [open], 2)).toBe(true);
    expect(canTransferAttack(open, c("clubs", 10), [open], 1)).toBe(false);
    expect(canTransferAttack(
      { ...open, defense: c("hearts", 11) },
      c("clubs", 10),
      [open],
      3,
    )).toBe(false);
  });
});
