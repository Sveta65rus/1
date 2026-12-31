import { createDeck, shuffleDeck } from "./deck.js";
import type { InitialDeal, RandomSource } from "./types.js";

export const STANDARD_HAND_SIZE = 6;
export const SIX_PLAYER_HAND_SIZE = 5;

/**
 * Deals clockwise, one card per player per round.
 * With six players, five cards are dealt to each so a draw pile and a
 * visible trump card remain in the 36-card variant.
 */
export function createInitialDeal(
  playerIds: readonly string[],
  random?: RandomSource,
  options: { readonly secondTrump?: boolean } = {},
): InitialDeal {
  if (playerIds.length < 2 || playerIds.length > 6) {
    throw new RangeError("A Durak table must have between 2 and 6 players");
  }
  if (new Set(playerIds).size !== playerIds.length) {
    throw new Error("Player IDs must be unique");
  }

  const handSize = playerIds.length === 6
    ? SIX_PLAYER_HAND_SIZE
    : STANDARD_HAND_SIZE;
  const shuffled = shuffleDeck(createDeck(), random);
  const hands = playerIds.map(() => [] as typeof shuffled);

  let cursor = 0;
  for (let round = 0; round < handSize; round += 1) {
    for (const hand of hands) {
      hand.push(shuffled[cursor++]!);
    }
  }

  const remaining = shuffled.slice(cursor);
  const trumpCard = remaining.pop();
  if (!trumpCard) {
    throw new Error("Unable to select trump card");
  }

  // The hidden card must bring a new suit, so take the first such card out of the draw pile.
  const hidden = options.secondTrump ? remaining.findIndex((card) => card.suit !== trumpCard.suit) : -1;
  const secondTrumpCard = hidden >= 0 ? remaining.splice(hidden, 1)[0] : undefined;

  return {
    ...(secondTrumpCard ? { secondTrumpCard } : {}),
    players: playerIds.map((playerId, index) => ({
      playerId,
      hand: hands[index]!,
    })),
    drawPile: remaining,
    trumpCard,
    trumpSuit: trumpCard.suit,
  };
}
