import { canAddAttack, canDefend, type AttackPair } from "./table.js";
import type { Card, GameMode, InitialDeal, Suit } from "./types.js";

export type GamePhase = "attack" | "defense" | "round-resolution" | "finished";

export interface PlayerState {
  readonly id: string;
  readonly hand: readonly Card[];
  readonly connected: boolean;
}

export interface RoomRules {
  readonly mode: GameMode;
  /** Whether players other than the attacker may add legal throw-in cards. */
  readonly allowOtherPlayersThrowIn: boolean;
  /** Maximum cards in one attack; never exceeds defender's starting hand size. */
  readonly maxAttackCards: number;
}

export interface GameState {
  readonly phase: GamePhase;
  readonly players: readonly PlayerState[];
  readonly attackerId: string;
  readonly defenderId: string;
  readonly trumpCard: Card;
  readonly trumpSuit: Suit;
  /** Hidden server-only draw pile. Never include it in a player view. */
  readonly drawPile: readonly Card[];
  readonly discardPile: readonly Card[];
  readonly table: readonly AttackPair[];
  readonly defenderInitialHandSize: number;
  readonly rules: RoomRules;
  readonly winnerIds: readonly string[];
}

export type GameAction =
  | { readonly type: "attack"; readonly cardId: string }
  | { readonly type: "throw-in"; readonly cardId: string }
  | { readonly type: "defend"; readonly pairIndex: number; readonly cardId: string }
  | { readonly type: "take" }
  | { readonly type: "finish-attack" };

export type GameEvent =
  | { readonly type: "card-attacked"; readonly playerId: string; readonly card: Card }
  | { readonly type: "card-thrown-in"; readonly playerId: string; readonly card: Card }
  | { readonly type: "card-defended"; readonly playerId: string; readonly pairIndex: number; readonly card: Card }
  | { readonly type: "defender-took"; readonly playerId: string; readonly cards: readonly Card[] }
  | { readonly type: "attack-finished"; readonly attackerId: string; readonly defenderId: string; readonly discardedCount: number };

export interface ActionResult {
  readonly state: GameState;
  readonly events: readonly GameEvent[];
}

export interface PlayerView {
  readonly phase: GamePhase;
  readonly you: { readonly id: string; readonly hand: readonly Card[] };
  readonly players: readonly { readonly id: string; readonly handCount: number; readonly connected: boolean }[];
  readonly attackerId: string;
  readonly defenderId: string;
  readonly trumpCard: Card;
  readonly trumpSuit: Suit;
  readonly table: readonly AttackPair[];
  readonly drawPileCount: number;
  readonly discardCount: number;
}

/** Creates an immutable server-side state from a completed initial deal. */
export function createGameState(
  deal: InitialDeal,
  options: {
    readonly mode: GameMode;
    readonly attackerId: string;
    readonly defenderId: string;
    readonly maxAttackCards?: number;
    readonly allowOtherPlayersThrowIn?: boolean;
  },
): GameState {
  if (options.mode === "chinese") {\n    throw new Error("Chinese Durak rules are not implemented yet");\n  }\n  const ids = deal.players.map((player) => player.playerId);
  if (ids.length < 2 || new Set(ids).size !== ids.length) {
    throw new Error("A game requires at least two players with unique IDs");
  }
  if (options.attackerId === options.defenderId || !ids.includes(options.attackerId) || !ids.includes(options.defenderId)) {
    throw new Error("Attacker and defender must be different players at this table");
  }
  const defender = deal.players.find((player) => player.playerId === options.defenderId)!;
  const maxAttackCards = options.maxAttackCards ?? defender.hand.length;
  if (!Number.isInteger(maxAttackCards) || maxAttackCards < 1) {
    throw new RangeError("maxAttackCards must be a positive integer");
  }
  return {
    phase: "attack",
    players: deal.players.map((player) => ({
      id: player.playerId,
      hand: [...player.hand],
      connected: true,
    })),
    attackerId: options.attackerId,
    defenderId: options.defenderId,
    trumpCard: deal.trumpCard,
    trumpSuit: deal.trumpSuit,
    drawPile: [...deal.drawPile],
    discardPile: [],
    table: [],
    defenderInitialHandSize: defender.hand.length,
    rules: {
      mode: options.mode,
      allowOtherPlayersThrowIn: options.allowOtherPlayersThrowIn ?? true,
      maxAttackCards,
    },
    winnerIds: [],
  };
}

function removeFromHand(players: readonly PlayerState[], playerId: string, cardId: string): {
  players: PlayerState[];
  card: Card;
} {
  const index = players.findIndex((player) => player.id === playerId);
  if (index < 0) throw new Error("Unknown player");
  const player = players[index]!;
  const cardIndex = player.hand.findIndex((card) => card.id === cardId);
  if (cardIndex < 0) throw new Error("Card is not in the acting player's hand");
  const card = player.hand[cardIndex]!;
  const nextPlayers = players.map((entry, i) => i === index
    ? { ...entry, hand: entry.hand.filter((_, j) => j !== cardIndex) }
    : entry);
  return { players: nextPlayers, card };
}

function requirePlayer(state: GameState, actorId: string): void {
  if (!state.players.some((player) => player.id === actorId)) throw new Error("Unknown player");
}

/** Applies one validated command and returns a new state plus public game events. */
export function applyAction(state: GameState, actorId: string, action: GameAction): ActionResult {
  requirePlayer(state, actorId);
  if (state.phase === "finished" || state.phase === "round-resolution") {
    throw new Error("No player action is accepted in this phase");
  }

  if (action.type === "attack") {
    if (state.phase !== "attack" || actorId !== state.attackerId || state.table.length !== 0) {
      throw new Error("Only the attacker may start an attack");
    }
    const removed = removeFromHand(state.players, actorId, action.cardId);
    const pair: AttackPair = { attack: removed.card };
    return {
      state: { ...state, phase: "defense", players: removed.players, table: [pair] },
      events: [{ type: "card-attacked", playerId: actorId, card: removed.card }],
    };
  }

  if (action.type === "throw-in") {
    if (state.phase !== "defense") throw new Error("Throw-ins are only allowed during defense");
    if (actorId === state.defenderId) throw new Error("The defender cannot add attack cards");
    if (actorId !== state.attackerId && !state.rules.allowOtherPlayersThrowIn) {
      throw new Error("This room allows throw-ins from the attacker only");
    }
    if (state.table.length >= Math.min(state.defenderInitialHandSize, state.rules.maxAttackCards)) {
      throw new Error("Attack card limit reached");
    }
    const player = state.players.find((entry) => entry.id === actorId)!;
    const card = player.hand.find((entry) => entry.id === action.cardId);
    if (!card || !canAddAttack(card, state.table, {
      trumpSuit: state.trumpSuit,
      defenderInitialHandSize: Math.min(state.defenderInitialHandSize, state.rules.maxAttackCards),
      maxPlayers: state.players.length,
    })) throw new Error("This card cannot be added to the attack");
    const removed = removeFromHand(state.players, actorId, action.cardId);
    return {
      state: { ...state, players: removed.players, table: [...state.table, { attack: removed.card }] },
      events: [{ type: "card-thrown-in", playerId: actorId, card: removed.card }],
    };
  }

  if (action.type === "defend") {
    if (state.phase !== "defense" || actorId !== state.defenderId) {
      throw new Error("Only the defender may play a defense card");
    }
    const pair = state.table[action.pairIndex];
    if (!pair) throw new Error("Unknown attack pair");
    const player = state.players.find((entry) => entry.id === actorId)!;
    const card = player.hand.find((entry) => entry.id === action.cardId);
    if (!card || !canDefend(pair, card, state.trumpSuit)) throw new Error("This card cannot defend that attack");
    const removed = removeFromHand(state.players, actorId, action.cardId);
    const table = state.table.map((entry, index) => index === action.pairIndex
      ? { ...entry, defense: removed.card }
      : entry);
    return {
      state: { ...state, players: removed.players, table },
      events: [{ type: "card-defended", playerId: actorId, pairIndex: action.pairIndex, card: removed.card }],
    };
  }

  if (action.type === "take") {
    if (state.phase !== "defense" || actorId !== state.defenderId) {
      throw new Error("Only the defender may take the table");
    }
    const cards = state.table.flatMap((pair) => pair.defense ? [pair.attack, pair.defense] : [pair.attack]);
    const players = state.players.map((player) => player.id === actorId
      ? { ...player, hand: [...player.hand, ...cards] }
      : player);
    return {
      state: { ...state, phase: "round-resolution", players, table: [] },
      events: [{ type: "defender-took", playerId: actorId, cards }],
    };
  }

  if (action.type === "finish-attack") {
    if (state.phase !== "defense" || actorId !== state.defenderId) {
      throw new Error("Only the defender may finish a fully defended attack");
    }
    if (state.table.length === 0 || state.table.some((pair) => pair.defense === undefined)) {
      throw new Error("Every attack card must be defended before finishing");
    }
    const cards = state.table.flatMap((pair) => pair.defense ? [pair.attack, pair.defense] : [pair.attack]);
    return {
      state: {
        ...state,
        phase: "round-resolution",
        table: [],
        discardPile: [...state.discardPile, ...cards],
      },
      events: [{
        type: "attack-finished",
        attackerId: state.attackerId,
        defenderId: state.defenderId,
        discardedCount: cards.length,
      }],
    };
  }

  const exhaustive: never = action;
  throw new Error(`Unsupported action: ${String(exhaustive)}`);
}

/** Safe projection for one client: never exposes opponents' cards or the draw pile. */
export function toPlayerView(state: GameState, playerId: string): PlayerView {
  const self = state.players.find((player) => player.id === playerId);
  if (!self) throw new Error("Unknown player");
  return {
    phase: state.phase,
    you: { id: self.id, hand: [...self.hand] },
    players: state.players.map((player) => ({
      id: player.id,
      handCount: player.hand.length,
      connected: player.connected,
    })),
    attackerId: state.attackerId,
    defenderId: state.defenderId,
    trumpCard: state.trumpCard,
    trumpSuit: state.trumpSuit,
    table: state.table.map((pair) => ({ ...pair })),
    drawPileCount: state.drawPile.length,
    discardCount: state.discardPile.length,
  };
}
