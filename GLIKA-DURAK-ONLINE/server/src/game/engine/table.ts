import { canBeat, canTransfer } from "./rules.js";
import type { Card, Suit } from "./types.js";

export interface AttackPair {
  readonly attack: Card;
  readonly defense?: Card;
}

export interface TableRulesContext {
  readonly trumpSuit: Suit;
  /** Defender's hand size when the attack began, not the current hand size. */
  readonly defenderInitialHandSize: number;
  readonly maxPlayers: number;
}

/** Ranks currently visible on either side of every card pair on the table. */
export function getTableRanks(pairs: readonly AttackPair[]): Set<Card["rank"]> {
  const ranks = new Set<Card["rank"]>();
  for (const pair of pairs) {
    ranks.add(pair.attack.rank);
    if (pair.defense) ranks.add(pair.defense.rank);
  }
  return ranks;
}

/** The first attack may be any card; later throw-ins must match a visible rank. */
export function canAddAttack(
  card: Card,
  pairs: readonly AttackPair[],
  context: TableRulesContext,
): boolean {
  if (pairs.length >= context.defenderInitialHandSize) return false;
  if (pairs.length === 0) return true;
  return getTableRanks(pairs).has(card.rank);
}

/** Defense can be placed only on an unanswered attack pair. */
export function canDefend(
  pair: AttackPair,
  defense: Card,
  trumpSuit: Suit | readonly Suit[],
): boolean {
  return pair.defense === undefined && canBeat(pair.attack, defense, trumpSuit);
}

/**
 * Transfer is allowed only before the current attack card has been defended.
 * The caller must additionally verify the next player is eligible and has
 * enough cards for the resulting attack.
 */
export function canTransferAttack(
  pair: AttackPair,
  transfer: Card,
  currentPairs: readonly AttackPair[],
  nextDefenderHandSize: number,
): boolean {
  if (pair.defense !== undefined || !canTransfer(pair.attack, transfer)) {
    return false;
  }
  return currentPairs.length + 1 <= nextDefenderHandSize;
}
