import { randomInt } from "node:crypto";
import { RANKS, SUITS, type Card, type RandomSource } from "./types.js";

export function createDeck(): Card[] {
  const cards: Card[] = [];
  for (const suit of SUITS) {
    for (const rank of RANKS) {
      cards.push({ id: `${suit}-${rank}`, suit, rank });
    }
  }
  return cards;
}

const secureRandom: RandomSource = {
  nextInt(maxExclusive: number): number {
    if (!Number.isSafeInteger(maxExclusive) || maxExclusive <= 0) {
      throw new RangeError("maxExclusive must be a positive safe integer");
    }
    return randomInt(maxExclusive);
  },
};

export function shuffleDeck(
  input: readonly Card[],
  random: RandomSource = secureRandom,
): Card[] {
  const cards = [...input];
  for (let i = cards.length - 1; i > 0; i -= 1) {
    const j = random.nextInt(i + 1);
    if (!Number.isInteger(j) || j < 0 || j > i) {
      throw new RangeError("RandomSource returned an out-of-range value");
    }
    [cards[i], cards[j]] = [cards[j]!, cards[i]!];
  }
  return cards;
}
