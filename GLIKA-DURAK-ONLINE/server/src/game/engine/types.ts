export const SUITS = ["clubs", "diamonds", "hearts", "spades"] as const;
export type Suit = (typeof SUITS)[number];

export const RANKS = [6, 7, 8, 9, 10, 11, 12, 13, 14] as const;
export type Rank = (typeof RANKS)[number];

export interface Card {
  readonly id: string;
  readonly suit: Suit;
  readonly rank: Rank;
}

export type GameMode = "throw-in" | "transfer" | "chinese";

export interface PlayerDeal {
  readonly playerId: string;
  readonly hand: Card[];
}

export interface InitialDeal {
  readonly players: PlayerDeal[];
  /** Cards still available to draw, excluding the exposed trump card. */
  readonly drawPile: Card[];
  readonly trumpCard: Card;
  readonly trumpSuit: Suit;
  /** A face-down card under the trump, drawn last of all; its suit then becomes a second trump. */
  readonly secondTrumpCard?: Card;
}

export interface RandomSource {
  /** Return an integer in [0, maxExclusive). */
  nextInt(maxExclusive: number): number;
}
