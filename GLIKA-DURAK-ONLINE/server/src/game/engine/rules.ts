import type { Card, Suit } from "./types.js";

/** Card strength within its suit: 6 < 7 < ... < 10 < J < Q < K < A. */
export function compareRanks(a: Card, b: Card): number {
  return a.rank - b.rank;
}

/** Whether attack can be beaten by defense under standard Durak rules. */
export function canBeat(attack: Card, defense: Card, trumps: Suit | readonly Suit[]): boolean {
  if (attack.suit === defense.suit) {
    return defense.rank > attack.rank;
  }
  // With two trump suits neither beats the other: only a higher card of the same suit does.
  const isTrump = (suit: Suit) => typeof trumps === "string" ? suit === trumps : trumps.includes(suit);
  return isTrump(defense.suit) && !isTrump(attack.suit);
}

/** A card can be transferred by rank only; table/turn limits are checked by the engine. */
export function canTransfer(attack: Card, transfer: Card): boolean {
  return attack.rank === transfer.rank;
}

export function sameRank(a: Card, b: Card): boolean {
  return a.rank === b.rank;
}
