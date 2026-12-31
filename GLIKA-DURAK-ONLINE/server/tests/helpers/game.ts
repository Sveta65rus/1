import { createGameState, type GameState } from "../../src/game/engine/state.js";
import type { Card, InitialDeal, Rank, Suit } from "../../src/game/engine/types.js";

const SUIT_BY_LETTER: Record<string, Suit> = { c: "clubs", d: "diamonds", h: "hearts", s: "spades" };

/** card("h10") -> ten of hearts; the short code doubles as the card id. */
export function card(code: string): Card {
  return { id: code, suit: SUIT_BY_LETTER[code[0]!]!, rank: Number(code.slice(1)) as Rank };
}

export const cards = (codes: string): Card[] => codes.split(" ").filter(Boolean).map(card);

/** Spades are trumps. Players are seated in key order; a attacks b. */
export function game(
  hands: Record<string, string>,
  options: {
    mode?: "throw-in" | "transfer";
    drawPile?: string;
    trump?: string;
    maxAttackCards?: number;
    allowOtherPlayersThrowIn?: boolean;
  } = {},
): GameState {
  const ids = Object.keys(hands);
  const deal: InitialDeal = {
    players: ids.map((playerId) => ({ playerId, hand: cards(hands[playerId]!) })),
    drawPile: cards(options.drawPile ?? ""),
    trumpCard: card(options.trump ?? "s6"),
    trumpSuit: "spades",
  };
  return createGameState(deal, {
    mode: options.mode ?? "throw-in",
    attackerId: ids[0]!,
    defenderId: ids[1]!,
    ...(options.maxAttackCards === undefined ? {} : { maxAttackCards: options.maxAttackCards }),
    ...(options.allowOtherPlayersThrowIn === undefined
      ? {}
      : { allowOtherPlayersThrowIn: options.allowOtherPlayersThrowIn }),
  });
}

export const handIds = (state: GameState, playerId: string): string[] =>
  state.players.find((player) => player.id === playerId)!.hand.map((entry) => entry.id);
