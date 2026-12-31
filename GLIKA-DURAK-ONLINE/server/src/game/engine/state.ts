import { canAddAttack, canDefend, type AttackPair } from "./table.js";
import { canTransfer } from "./rules.js";
import {
  applyChineseAction, chineseTimeout, removeChinesePlayer, toChineseView,
  type ChineseState, type ChineseView,
} from "./chinese.js";
import type { Card, GameMode, InitialDeal, Suit } from "./types.js";

export type GamePhase = "attack" | "defense" | "round-resolution" | "finished";

export interface PlayerState {
  readonly id: string;
  readonly hand: readonly Card[];
  readonly connected: boolean;
}

export interface RoomRules {
  readonly mode: GameMode;
  readonly allowOtherPlayersThrowIn: boolean;
  readonly maxAttackCards: number;
  /** After "take" or "bito" the others get a short last chance to throw in. */
  readonly lastChance?: boolean;
}

export interface GameState {
  readonly phase: GamePhase;
  readonly players: readonly PlayerState[];
  readonly attackerId: string;
  readonly defenderId: string;
  readonly trumpCard: Card;
  readonly trumpSuit: Suit;
  /** Hidden server-only draw pile. The exposed trump is drawn after this pile. */
  readonly drawPile: readonly Card[];
  readonly trumpCardAvailable: boolean;
  /** Optional second trump: hidden until drawn, then `revealed` for the rest of the game. */
  readonly secondTrump?: { readonly card: Card; readonly revealed: boolean };
  readonly discardPile: readonly Card[];
  readonly table: readonly AttackPair[];
  readonly defenderInitialHandSize: number;
  readonly rules: RoomRules;
  readonly winnerIds: readonly string[];
  readonly lastRoundWasTaken: boolean;
  /** Set only when the draw pile, including the exposed trump, is empty. */
  readonly loserId: string | null;
  /** The round is about to end: cards may still be thrown in until the server's short deadline. */
  readonly closing?: "take" | "bito";
  /** Present only in Chinese Durak, which keeps its own pile and face-down triples. */
  readonly chinese?: ChineseState;
}

export type GameAction =
  | { readonly type: "attack"; readonly cardId: string }
  | { readonly type: "throw-in"; readonly cardId: string }
  | { readonly type: "transfer"; readonly cardId: string }
  | { readonly type: "defend"; readonly pairIndex: number; readonly cardId: string }
  | { readonly type: "take" }
  // Chinese Durak only
  | { readonly type: "play"; readonly cardIds: readonly string[] }
  | { readonly type: "under"; readonly cardIds: readonly string[] }
  | { readonly type: "blind"; readonly index: number }
  | { readonly type: "finish-attack" };

export type GameEvent =
  | { readonly type: "card-attacked"; readonly playerId: string; readonly card: Card }
  | { readonly type: "card-thrown-in"; readonly playerId: string; readonly card: Card }
  | { readonly type: "attack-transferred"; readonly fromPlayerId: string; readonly toPlayerId: string; readonly card: Card }
  | { readonly type: "card-defended"; readonly playerId: string; readonly pairIndex: number; readonly card: Card }
  | { readonly type: "defender-took"; readonly playerId: string; readonly cards: readonly Card[] }
  | { readonly type: "attack-finished"; readonly attackerId: string; readonly defenderId: string; readonly discardedCount: number }
  | { readonly type: "cards-drawn"; readonly playerId: string; readonly cards: readonly Card[] }
  | { readonly type: "chinese-move"; readonly playerId: string; readonly move: "play" | "under" | "take" | "blind-failed"; readonly cards: readonly Card[]; readonly burnt: boolean }
  | { readonly type: "round-closing"; readonly kind: "take" | "bito" }
  | { readonly type: "turn-timed-out"; readonly playerId: string }
  | { readonly type: "player-skipped"; readonly playerId: string };

export interface ActionResult {
  readonly state: GameState;
  readonly events: readonly GameEvent[];
}

export interface RoundResolutionResult {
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
  readonly trumpCardAvailable: boolean;
  readonly table: readonly AttackPair[];
  readonly drawPileCount: number;
  /** Present when the game has a second trump; the card only once everyone may see it. */
  readonly secondTrump?: { readonly card?: Card };
  readonly discardCount: number;
  readonly winnerIds: readonly string[];
  readonly loserId: string | null;
  readonly chinese?: ChineseView;
  readonly closing?: "take" | "bito";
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
    readonly lastChance?: boolean;
  },
): GameState {
  if (options.mode === "chinese") {
    throw new Error("Chinese Durak is dealt by createChineseGame");
  }
  const ids = deal.players.map((player) => player.playerId);
  if (ids.length < 2 || ids.length > 6 || new Set(ids).size !== ids.length) {
    throw new Error("A game requires 2–6 players with unique IDs");
  }
  if (options.attackerId === options.defenderId || !ids.includes(options.attackerId) || !ids.includes(options.defenderId)) {
    throw new Error("Attacker and defender must be different players at this table");
  }
  const defender = deal.players.find((player) => player.playerId === options.defenderId)!;
  const maxAttackCards = options.maxAttackCards ?? 6;
  if (!Number.isInteger(maxAttackCards) || maxAttackCards < 1 || maxAttackCards > 6) {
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
    trumpCardAvailable: true,
    ...(deal.secondTrumpCard ? { secondTrump: { card: deal.secondTrumpCard, revealed: false } } : {}),
    discardPile: [],
    table: [],
    defenderInitialHandSize: defender.hand.length,
    rules: {
      mode: options.mode,
      allowOtherPlayersThrowIn: options.allowOtherPlayersThrowIn ?? true,
      maxAttackCards,
      ...(options.lastChance ? { lastChance: true } : {}),
    },
    winnerIds: [],
    lastRoundWasTaken: false,
    loserId: null,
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

function nextPlayerId(state: GameState, playerId: string, eligibleIds?: ReadonlySet<string>): string {
  const start = state.players.findIndex((player) => player.id === playerId);
  if (start < 0) throw new Error("Unknown player");
  for (let offset = 1; offset <= state.players.length; offset += 1) {
    const candidate = state.players[(start + offset) % state.players.length]!;
    if (!eligibleIds || eligibleIds.has(candidate.id)) return candidate.id;
  }
  throw new Error("No eligible player remains");
}

export function availableDrawCount(state: GameState): number {
  return state.drawPile.length + (state.trumpCardAvailable ? 1 : 0)
    + (state.secondTrump && !state.secondTrump.revealed ? 1 : 0);
}

export function trumpSuits(state: GameState): readonly Suit[] {
  return state.secondTrump?.revealed ? [state.trumpSuit, state.secondTrump.card.suit] : [state.trumpSuit];
}

/** Once the deck is empty, a player without cards has left the game. */
function seatedPlayerIds(state: GameState): Set<string> {
  const deckEmpty = availableDrawCount(state) === 0;
  return new Set(state.players
    .filter((player) => !deckEmpty || player.hand.length > 0)
    .map((player) => player.id));
}

/** True once every attack card is covered: the next word belongs to the attacker. */
export function isFullyDefended(state: GameState): boolean {
  return state.table.length > 0 && state.table.every((pair) => pair.defense !== undefined);
}

/** Could anybody still add a card? Looks only at public facts, so the pause reveals nothing about hands. */
function canStillThrow(state: GameState, kind: "take" | "bito"): boolean {
  if (state.table.length >= Math.min(state.defenderInitialHandSize, state.rules.maxAttackCards)) return false;
  return state.players.some((player) => player.id !== state.defenderId && player.hand.length > 0
    // whoever said "bito" has already had their say
    && (kind === "take" || player.id !== state.attackerId)
    && (player.id === state.attackerId || state.rules.allowOtherPlayersThrowIn));
}

const tableCardsOf = (state: GameState): Card[] =>
  state.table.flatMap((pair) => pair.defense ? [pair.attack, pair.defense] : [pair.attack]);

const withoutClosing = ({ closing: _closing, ...state }: GameState): GameState => state;

/** The defender picks up the whole table. */
function takeTable(state: GameState): ActionResult {
  const cards = tableCardsOf(state);
  const players = state.players.map((player) => player.id === state.defenderId
    ? { ...player, hand: [...player.hand, ...cards] }
    : player);
  return {
    state: { ...withoutClosing(state), phase: "round-resolution", players, table: [], lastRoundWasTaken: true },
    events: [{ type: "defender-took", playerId: state.defenderId, cards }],
  };
}

/** A beaten table goes to the discard pile. */
function discardTable(state: GameState): ActionResult {
  const cards = tableCardsOf(state);
  return {
    state: {
      ...withoutClosing(state),
      phase: "round-resolution",
      table: [],
      discardPile: [...state.discardPile, ...cards],
      lastRoundWasTaken: false,
    },
    events: [{
      type: "attack-finished",
      attackerId: state.attackerId,
      defenderId: state.defenderId,
      discardedCount: cards.length,
    }],
  };
}

/** Applies one validated player command. Round progression is performed by resolveRound. */
export function applyAction(state: GameState, actorId: string, action: GameAction): ActionResult {
  requirePlayer(state, actorId);
  if (state.phase === "finished" || state.phase === "round-resolution") {
    throw new Error("No player action is accepted in this phase");
  }
  if (state.chinese) return applyChineseAction(state, actorId, action);
  if (action.type === "play" || action.type === "under" || action.type === "blind") {
    throw new Error("This action belongs to Chinese Durak");
  }
  if (state.closing) {
    if (action.type !== "throw-in") throw new Error("Only throw-ins are accepted while the round is closing");
    if (state.closing === "bito" && actorId === state.attackerId) throw new Error("The attacker has already finished");
  }

  if (action.type === "attack") {
    if (state.phase !== "attack" || actorId !== state.attackerId || state.table.length !== 0) {
      throw new Error("Only the attacker may start an attack");
    }
    const removed = removeFromHand(state.players, actorId, action.cardId);
    return {
      state: { ...state, phase: "defense", players: removed.players, table: [{ attack: removed.card }] },
      events: [{ type: "card-attacked", playerId: actorId, card: removed.card }],
    };
  }

  if (action.type === "throw-in") {
    if (state.phase !== "defense") throw new Error("Throw-ins are only allowed during defense");
    if (actorId === state.defenderId) throw new Error("The defender cannot add attack cards");
    if (actorId !== state.attackerId && !state.rules.allowOtherPlayersThrowIn) {
      throw new Error("This room allows throw-ins from the attacker only");
    }
    const cap = Math.min(state.defenderInitialHandSize, state.rules.maxAttackCards);
    if (state.table.length >= cap) throw new Error("Attack card limit reached");
    const player = state.players.find((entry) => entry.id === actorId)!;
    const card = player.hand.find((entry) => entry.id === action.cardId);
    if (!card || !canAddAttack(card, state.table, {
      trumpSuit: state.trumpSuit,
      defenderInitialHandSize: cap,
      maxPlayers: state.players.length,
    })) throw new Error("This card cannot be added to the attack");
    const removed = removeFromHand(state.players, actorId, action.cardId);
    const thrown: GameState = { ...state, players: removed.players, table: [...state.table, { attack: removed.card }] };
    const event: GameEvent = { type: "card-thrown-in", playerId: actorId, card: removed.card };
    // a card added after "bito" reopens the defence; after "take" it only goes into the defender's pile
    if (state.closing === "bito") return { state: withoutClosing(thrown), events: [event] };
    if (state.closing === "take" && !canStillThrow(thrown, "take")) {
      const taken = takeTable(thrown);
      return { state: taken.state, events: [event, ...taken.events] };
    }
    return { state: thrown, events: [event] };
  }

  if (action.type === "transfer") {
    if (state.rules.mode !== "transfer") throw new Error("Transfer is disabled in this game mode");
    if (state.phase !== "defense" || actorId !== state.defenderId) {
      throw new Error("Only the current defender may transfer the attack");
    }
    if (state.table.some((pair) => pair.defense !== undefined)) {
      throw new Error("An attack cannot be transferred after defense has started");
    }
    const removedCandidate = state.players.find((player) => player.id === actorId)!.hand
      .find((card) => card.id === action.cardId);
    if (!removedCandidate || !state.table.some((pair => canTransfer(pair.attack, removedCandidate)))) {
      throw new Error("A transfer card must match an attack rank");
    }
    const candidates = seatedPlayerIds(state);
    candidates.delete(actorId);
    if (candidates.size === 0) throw new Error("The next defender does not have enough cards for this transfer");
    const nextDefenderId = nextPlayerId(state, actorId, candidates);
    const nextDefender = state.players.find((player) => player.id === nextDefenderId)!;
    if (state.table.length + 1 > Math.min(nextDefender.hand.length, state.rules.maxAttackCards)) {
      throw new Error("The next defender does not have enough cards for this transfer");
    }
    const removed = removeFromHand(state.players, actorId, action.cardId);
    return {
      state: {
        ...state,
        players: removed.players,
        attackerId: actorId,
        defenderId: nextDefenderId,
        defenderInitialHandSize: nextDefender.hand.length,
        table: [...state.table, { attack: removed.card }],
      },
      events: [{ type: "attack-transferred", fromPlayerId: actorId, toPlayerId: nextDefenderId, card: removed.card }],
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
    if (!card || !canDefend(pair, card, trumpSuits(state))) throw new Error("This card cannot defend that attack");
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
    if (state.rules.lastChance && canStillThrow(state, "take")) {
      return { state: { ...state, closing: "take" }, events: [{ type: "round-closing", kind: "take" }] };
    }
    return takeTable(state);
  }

  if (action.type === "finish-attack") {
    if (state.phase !== "defense" || actorId !== state.attackerId) {
      throw new Error("Only the attacker may finish a fully defended attack");
    }
    if (state.table.length === 0 || state.table.some((pair) => pair.defense === undefined)) {
      throw new Error("Every attack card must be defended before finishing");
    }
    if (state.rules.lastChance && canStillThrow(state, "bito")) {
      return { state: { ...state, closing: "bito" }, events: [{ type: "round-closing", kind: "bito" }] };
    }
    return discardTable(state);
  }

  const exhaustive: never = action;
  throw new Error(`Unsupported action: ${String(exhaustive)}`);
}

/**
 * Applies a server-detected turn timeout. The room scheduler, not the client,
 * decides when the authoritative deadline has expired.
 * A timed-out defender takes the table; an attacker skips the attack; a
 * non-defender's expired throw-in opportunity is skipped.
 */
export function resolveTurnTimeout(state: GameState, playerId: string): ActionResult {
  requirePlayer(state, playerId);
  if (state.phase === "finished" || state.phase === "round-resolution") {
    throw new Error("No timeout can be resolved in this phase");
  }
  if (state.chinese) return chineseTimeout(state, playerId);
  // the last chance is over, whoever the deadline was recorded for
  if (state.closing) return state.closing === "take" ? takeTable(state) : discardTable(state);

  // Nothing left to beat: an expired turn ends the round, it never makes the defender take.
  // The defender is accepted too, for deadlines persisted before this rule.
  if (state.phase === "defense" && isFullyDefended(state)
      && (playerId === state.attackerId || playerId === state.defenderId)) {
    const finished = applyAction(state, state.attackerId, { type: "finish-attack" });
    return {
      state: finished.state,
      events: [{ type: "turn-timed-out", playerId }, ...finished.events],
    };
  }

  if (state.phase === "defense" && playerId === state.defenderId) {
    const taken = applyAction(state, playerId, { type: "take" });
    return {
      state: taken.state,
      events: [{ type: "turn-timed-out", playerId }, ...taken.events],
    };
  }

  if (state.phase === "attack") {
    if (playerId !== state.attackerId) {
      throw new Error("Only the current attacker can time out during the attack phase");
    }
    const seated = seatedPlayerIds(state);
    const nextAttackerId = nextPlayerId(state, playerId, seated);
    const nextDefenderId = nextPlayerId(state, nextAttackerId, seated);
    return {
      state: {
        ...state,
        attackerId: nextAttackerId,
        defenderId: nextDefenderId,
        defenderInitialHandSize: state.players.find((player) => player.id === nextDefenderId)!.hand.length,
      },
      events: [
        { type: "turn-timed-out", playerId },
        { type: "player-skipped", playerId },
      ],
    };
  }

  if (state.phase === "defense" && playerId !== state.defenderId) {
    if (playerId !== state.attackerId && !state.rules.allowOtherPlayersThrowIn) {
      throw new Error("This player has no throw-in opportunity in this room");
    }
    return {
      state,
      events: [
        { type: "turn-timed-out", playerId },
        { type: "player-skipped", playerId },
      ],
    };
  }

  throw new Error("Timeout does not match the current player opportunity");
}

/**
 * Resolves a completed attack: draws in attack order up to six cards, rotates
 * attacker/defender, and detects the final loser after the deck is exhausted.
 * Call exactly once after applyAction returns phase "round-resolution".
 */
export function resolveRound(state: GameState): RoundResolutionResult {
  if (state.phase !== "round-resolution") {
    throw new Error("Only a completed round can be resolved");
  }

  const drawOrder: string[] = [];
  let cursor = state.attackerId;
  for (let i = 0; i < state.players.length; i += 1) {
    drawOrder.push(cursor);
    cursor = nextPlayerId(state, cursor);
  }

  let drawPile = [...state.drawPile];
  let trumpCardAvailable = state.trumpCardAvailable;
  let secondTrump = state.secondTrump;
  const players = state.players.map((player) => ({ ...player, hand: [...player.hand] }));
  const drawn: Array<{ playerId: string; cards: Card[] }> = [];

  for (const playerId of drawOrder) {
    const player = players.find((entry) => entry.id === playerId)!;
    const cards: Card[] = [];
    while (player.hand.length + cards.length < 6
        && (drawPile.length > 0 || trumpCardAvailable || (secondTrump && !secondTrump.revealed))) {
      if (drawPile.length > 0) {
        cards.push(drawPile.pop()!);
      } else if (trumpCardAvailable) {
        cards.push(state.trumpCard);
        trumpCardAvailable = false;
      } else {
        cards.push(secondTrump!.card);
        secondTrump = { card: secondTrump!.card, revealed: true };
      }
    }
    if (cards.length > 0) {
      const index = players.findIndex((entry) => entry.id === playerId);
      players[index] = { ...player, hand: [...player.hand, ...cards] };
      drawn.push({ playerId, cards });
    }
  }

  const remainingDrawCount = availableDrawCount({ ...state, drawPile, trumpCardAvailable, ...(secondTrump ? { secondTrump } : {}) });
  if (remainingDrawCount === 0) {
    const stillInGame = players.filter((player) => player.hand.length > 0);
    if (stillInGame.length <= 1) {
      const loserId = stillInGame[0]?.id ?? null;
      const winnerIds = players.filter((player) => player.id !== loserId).map((player) => player.id);
      const nextState: GameState = {
        ...state,
        phase: "finished",
        players,
        drawPile,
        trumpCardAvailable,
        ...(secondTrump ? { secondTrump } : {}),
        winnerIds,
        loserId,
        table: [],
      };
      return {
        state: nextState,
        events: drawn.map(({ playerId, cards }) => ({
          type: "cards-drawn" as const,
          playerId,
          cards,
        })),
      };
    }
  }

  const oldDefenderId = state.defenderId;
  let nextAttackerId: string;
  let nextDefenderId: string;
  if (!state.lastRoundWasTaken) {
    // Successful defense: the previous defender attacks next.
    nextAttackerId = oldDefenderId;
    nextDefenderId = nextPlayerId(state, nextAttackerId);
  } else {
    // A take was resolved: the next seat after the taker starts the next attack.
    nextAttackerId = nextPlayerId(state, oldDefenderId);
    nextDefenderId = nextPlayerId(state, nextAttackerId);
  }

  if (remainingDrawCount === 0) {
    const eligible = new Set(players.filter((player) => player.hand.length > 0).map((player) => player.id));
    if (eligible.size >= 2) {
      if (!eligible.has(nextAttackerId)) nextAttackerId = nextPlayerId(state, nextAttackerId, eligible);
      nextDefenderId = nextPlayerId(state, nextAttackerId, eligible);
    }
  }

  const nextDefender = players.find((player) => player.id === nextDefenderId)!;
  const nextState: GameState = {
    ...state,
    phase: "attack",
    players,
    attackerId: nextAttackerId,
    defenderId: nextDefenderId,
    drawPile,
    trumpCardAvailable,
    ...(secondTrump ? { secondTrump } : {}),
    table: [],
    defenderInitialHandSize: nextDefender.hand.length,
    winnerIds: [],
    lastRoundWasTaken: false,
    loserId: null,
  };
  return {
    state: nextState,
    events: drawn.map(({ playerId, cards }) => ({
      type: "cards-drawn" as const,
      playerId,
      cards,
    })),
  };
}

/**
 * A player gives up their seat for good. Their cards go to the discard pile; if
 * they were attacking or defending, the unfinished round is discarded too.
 */
export function removePlayer(state: GameState, playerId: string): GameState {
  const leaver = state.players.find((player) => player.id === playerId);
  if (!leaver || state.phase === "finished") return state;
  if (state.chinese) return removeChinesePlayer(state, playerId);
  const players = state.players.filter((player) => player !== leaver);
  const inRound = playerId === state.attackerId || playerId === state.defenderId;
  const tableCards = inRound
    ? state.table.flatMap((pair) => pair.defense ? [pair.attack, pair.defense] : [pair.attack])
    : [];
  const next: GameState = {
    ...state,
    players,
    discardPile: [...state.discardPile, ...leaver.hand, ...tableCards],
    table: inRound ? [] : state.table,
  };
  const deckEmpty = availableDrawCount(state) === 0;
  const stillPlaying = players.filter((player) => !deckEmpty || player.hand.length > 0);
  if (stillPlaying.length < 2) {
    const loserId = players.length < 2 ? playerId : stillPlaying[0]?.id ?? null;
    return {
      ...withoutClosing(next),
      phase: "finished",
      table: [],
      discardPile: [...state.discardPile, ...leaver.hand,
        ...state.table.flatMap((pair) => pair.defense ? [pair.attack, pair.defense] : [pair.attack])],
      loserId,
      winnerIds: players.filter((player) => player.id !== loserId).map((player) => player.id),
    };
  }
  if (!inRound) return next;
  const eligible = new Set(stillPlaying.map((player) => player.id));
  const attackerId = playerId !== state.attackerId && eligible.has(state.attackerId)
    ? state.attackerId
    : nextPlayerId(state, playerId === state.attackerId ? playerId : state.attackerId, eligible);
  const defenderId = nextPlayerId(next, attackerId, eligible);
  return {
    ...withoutClosing(next),
    phase: "attack",
    attackerId,
    defenderId,
    defenderInitialHandSize: players.find((player) => player.id === defenderId)!.hand.length,
    lastRoundWasTaken: false,
  };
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
    trumpCardAvailable: state.trumpCardAvailable,
    table: state.table.map((pair) => ({ ...pair })),
    drawPileCount: availableDrawCount(state),
    ...(state.secondTrump ? { secondTrump: state.secondTrump.revealed ? { card: state.secondTrump.card } : {} } : {}),
    discardCount: state.discardPile.length,
    winnerIds: [...state.winnerIds],
    loserId: state.loserId,
    ...(state.chinese ? { chinese: toChineseView(state.chinese) } : {}),
    ...(state.closing ? { closing: state.closing } : {}),
  };
}
