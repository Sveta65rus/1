/*
 * Chinese Durak, ported from GlikaMind (glika-fantasy/game/china.js).
 * Diamonds are always trumps; clubs are beaten by clubs only; the queen of spades
 * beats anything and discards the pile at once. A player who cannot or will not
 * beat takes the single bottom card. A pile as large as the circle is discarded.
 */
import { createDeck, shuffleDeck } from "./deck.js";
import type { ActionResult, GameAction, GameEvent, GameState } from "./state.js";
import type { Card, RandomSource, Suit } from "./types.js";

export interface ChineseOptions {
  /** Face-down triples dealt to each player. */
  readonly packs: 0 | 1 | 2;
  /** Open a triple one card at a time, blind, instead of taking it into the hand. */
  readonly single: boolean;
  /** Runs of one suit may be played at once, or slipped under the bottom card. */
  readonly fast: boolean;
}

export interface ChineseState {
  /** Face-up pile, bottom card first. */
  readonly pile: readonly Card[];
  /** Hidden server-only triples per player; the first one is played next. */
  readonly packs: Readonly<Record<string, readonly (readonly Card[])[]>>;
  readonly single: boolean;
  readonly fast: boolean;
  /** Players who have got rid of all their cards. */
  readonly out: readonly string[];
}

export interface ChineseView {
  readonly pile: readonly Card[];
  /** How many triples each player still has and how many cards are in the next one. */
  readonly packs: Readonly<Record<string, { readonly count: number; readonly next: number }>>;
  readonly single: boolean;
  readonly fast: boolean;
  readonly out: readonly string[];
}

const TRUMP: Suit = "diamonds";
const QUEEN_OF_SPADES = (card: Card): boolean => card.suit === "spades" && card.rank === 12;

export function chineseBeats(card: Card, target: Card): boolean {
  if (QUEEN_OF_SPADES(card)) return true;
  if (card.suit === target.suit) return card.rank > target.rank;
  return card.suit === TRUMP && target.suit !== "clubs";
}

export function createChineseGame(
  playerIds: readonly string[],
  options: ChineseOptions,
  random?: RandomSource,
): GameState {
  if (playerIds.length < 2 || playerIds.length > 4 || new Set(playerIds).size !== playerIds.length) {
    throw new RangeError("Chinese Durak is played by 2–4 players with unique IDs");
  }
  if (![0, 1, 2].includes(options.packs)) throw new RangeError("packs must be 0, 1 or 2");
  const deck = shuffleDeck(createDeck(), random);
  const packs: Record<string, Card[][]> = {};
  const players = playerIds.map((id) => {
    packs[id] = Array.from({ length: options.packs }, () => deck.splice(-3));
    return { id, hand: deck.splice(-3), connected: true };
  });
  // the holder of the lowest trump starts
  const lowest = (hand: readonly Card[]) => Math.min(99, ...hand.filter((card) => card.suit === TRUMP).map((card) => card.rank));
  let first = 0;
  players.forEach((player, index) => { if (lowest(player.hand) < lowest(players[first]!.hand)) first = index; });
  return {
    phase: "attack",
    players,
    attackerId: players[first]!.id,
    defenderId: players[(first + 1) % players.length]!.id,
    // there is no exposed trump card in this mode; the field only names the suit
    trumpCard: { id: "trump-diamonds", suit: TRUMP, rank: 6 },
    trumpSuit: TRUMP,
    drawPile: deck,
    trumpCardAvailable: false,
    discardPile: [],
    table: [],
    defenderInitialHandSize: 3,
    rules: { mode: "chinese", allowOtherPlayersThrowIn: false, maxAttackCards: 6 },
    winnerIds: [],
    lastRoundWasTaken: false,
    loserId: null,
    chinese: { pile: [], packs, single: options.single, fast: options.fast, out: [] },
  };
}

function nextSeat(state: GameState, playerId: string, out: ReadonlySet<string>): string {
  const start = state.players.findIndex((player) => player.id === playerId);
  for (let offset = 1; offset <= state.players.length; offset += 1) {
    const candidate = state.players[(start + offset) % state.players.length]!;
    if (!out.has(candidate.id)) return candidate.id;
  }
  throw new Error("No eligible player remains");
}

/** Same suit, each card exactly one rank above the previous one. */
function isRun(cards: readonly Card[]): boolean {
  return cards.every((card, i) => i === 0 || (card.suit === cards[0]!.suit && card.rank === cards[i - 1]!.rank + 1));
}

export function applyChineseAction(state: GameState, actorId: string, action: GameAction): ActionResult {
  const chinese = state.chinese!;
  if (state.phase !== "attack" || actorId !== state.attackerId) throw new Error("It is not this player's turn");
  const player = state.players.find((entry) => entry.id === actorId)!;
  let hand = [...player.hand];
  let pile = [...chinese.pile];
  let discard = [...state.discardPile];
  let packs = [...(chinese.packs[actorId] ?? [])];
  const drawPile = [...state.drawPile];
  const alive = state.players.length - chinese.out.length;
  const top = (): Card | undefined => pile[pile.length - 1];
  const fits = (card: Card) => { const target = top(); return !target || chineseBeats(card, target); };
  const fromPacks = hand.length === 0 && packs.length > 0;

  let move: "play" | "under" | "take" | "blind-failed";
  let shown: Card[] = [];
  let taken: Card | undefined;
  let burnt = false;
  const takeBottom = () => {
    taken = pile.shift();
    if (taken) hand.push(taken);
  };
  const put = (cards: Card[], under: boolean) => {
    if (under) pile.unshift(...cards); else pile.push(...cards);
    if (cards.some(QUEEN_OF_SPADES) || pile.length >= alive) {
      discard = [...discard, ...pile];
      pile = [];
      burnt = true;
    }
  };

  if (action.type === "take") {
    if (pile.length === 0) throw new Error("There is nothing to take");
    move = "take";
    takeBottom();
    shown = [taken!];
  } else if (action.type === "blind") {
    if (!fromPacks) throw new Error("There is no card to open blind");
    const triple = [...packs[0]!];
    const [card] = triple.splice(action.index, 1);
    if (!card) throw new Error("Unknown face-down card");
    packs = triple.length ? [triple, ...packs.slice(1)] : packs.slice(1);
    shown = [card];
    if (fits(card)) {
      move = "play";
      put([card], false);
    } else {
      // the card stays with the player, who takes the bottom card on top of that
      move = "blind-failed";
      hand.push(card);
      takeBottom();
    }
  } else if (action.type === "play" || action.type === "under") {
    const ids = new Set(action.cardIds);
    const cards = hand.filter((card) => ids.has(card.id)).sort((a, b) => a.rank - b.rank);
    if (cards.length === 0 || cards.length !== action.cardIds.length) throw new Error("Card is not in the acting player's hand");
    if (cards.length > 1 && (!chinese.fast || !isRun(cards))) throw new Error("These cards cannot be played together");
    if (action.type === "under") {
      const low = pile[0];
      const highest = cards[cards.length - 1]!;
      if (!chinese.fast || !low || highest.suit !== low.suit || highest.rank !== low.rank - 1) {
        throw new Error("These cards cannot go under the pile");
      }
    } else if (!fits(cards[0]!)) {
      throw new Error("This card does not beat the pile");
    }
    move = action.type;
    shown = cards;
    hand = hand.filter((card) => !ids.has(card.id));
    put(cards, action.type === "under");
  } else {
    throw new Error("This action is not part of Chinese Durak");
  }

  while (hand.length < 3 && drawPile.length > 0) hand.push(drawPile.pop()!);
  // hand and deck are empty: the next triple comes into the hand at once
  if (!chinese.single && hand.length === 0 && packs.length > 0) { hand = [...packs[0]!]; packs = packs.slice(1); }

  const next: GameState = {
    ...state,
    players: state.players.map((entry) => entry.id === actorId ? { ...entry, hand } : entry),
    drawPile,
    discardPile: discard,
    chinese: { ...chinese, pile, packs: { ...chinese.packs, [actorId]: packs } },
  };
  return {
    state: passTurn(next, actorId, burnt),
    events: [{ type: "chinese-move", playerId: actorId, move, cards: shown, burnt }],
  };
}

/** Hand the turn on; once the circle is complete, those without cards leave the game. */
function passTurn(state: GameState, actorId: string, burnt: boolean): GameState {
  const chinese = state.chinese!;
  let out = new Set(chinese.out);
  if (chinese.pile.length === 0) {
    out = new Set([...out, ...state.players
      .filter((player) => player.hand.length === 0 && (chinese.packs[player.id]?.length ?? 0) === 0)
      .map((player) => player.id)]);
    const left = state.players.filter((player) => !out.has(player.id));
    if (left.length < 2) {
      const loserId = left[0]?.id ?? null;
      return {
        ...state,
        phase: "finished",
        chinese: { ...chinese, out: [...out] },
        loserId,
        winnerIds: state.players.filter((player) => player.id !== loserId).map((player) => player.id),
      };
    }
  }
  // after a discard the one who laid the last card starts; otherwise the next seat
  const turn = burnt && !out.has(actorId) ? actorId : nextSeat(state, actorId, out);
  return {
    ...state,
    chinese: { ...chinese, out: [...out] },
    attackerId: turn,
    defenderId: nextSeat(state, turn, out),
  };
}

/** An expired turn takes the bottom card; on an empty pile the weakest card is played. */
export function chineseTimeout(state: GameState, playerId: string): ActionResult {
  if (state.phase !== "attack" || playerId !== state.attackerId) {
    throw new Error("Timeout does not match the current player opportunity");
  }
  const chinese = state.chinese!;
  const hand = state.players.find((player) => player.id === playerId)!.hand;
  const weakest = [...hand].sort((a, b) =>
    Number(QUEEN_OF_SPADES(a)) - Number(QUEEN_OF_SPADES(b))
    || Number(a.suit === TRUMP) - Number(b.suit === TRUMP) || a.rank - b.rank)[0];
  const action: GameAction = chinese.pile.length > 0 ? { type: "take" }
    : weakest ? { type: "play", cardIds: [weakest.id] }
    : { type: "blind", index: 0 };
  const applied = applyChineseAction(state, playerId, action);
  return { state: applied.state, events: [{ type: "turn-timed-out", playerId } satisfies GameEvent, ...applied.events] };
}

/** A player gives up the seat: their cards are discarded and the circle shrinks. */
export function removeChinesePlayer(state: GameState, playerId: string): GameState {
  const chinese = state.chinese!;
  const leaver = state.players.find((player) => player.id === playerId)!;
  const players = state.players.filter((player) => player !== leaver);
  const { [playerId]: theirPacks = [], ...packs } = chinese.packs;
  const out = new Set(chinese.out.filter((id) => id !== playerId));
  let discard = [...state.discardPile, ...leaver.hand, ...theirPacks.flat()];
  let pile = chinese.pile;
  const alive = players.length - out.size;
  if (alive < 2) {
    const loserId = players.length < 2 ? playerId : players.find((player) => !out.has(player.id))?.id ?? null;
    return {
      ...state,
      phase: "finished",
      players,
      discardPile: [...discard, ...pile],
      chinese: { ...chinese, pile: [], packs, out: [...out] },
      loserId,
      winnerIds: players.filter((player) => player.id !== loserId).map((player) => player.id),
    };
  }
  const completed = pile.length >= alive;
  if (completed) { discard = [...discard, ...pile]; pile = []; }
  const turn = state.attackerId === playerId ? nextSeat(state, playerId, new Set([...out, playerId])) : state.attackerId;
  const next: GameState = {
    ...state,
    players,
    discardPile: discard,
    attackerId: turn,
    chinese: { ...chinese, pile, packs, out: [...out] },
  };
  const settled = { ...next, defenderId: nextSeat(next, turn, out) };
  if (!completed) return settled;
  // the circle ended because of the departure: let players without cards leave too
  const done = players.filter((player) => player.hand.length === 0 && (packs[player.id]?.length ?? 0) === 0);
  if (done.length === 0) return settled;
  const gone = new Set([...out, ...done.map((player) => player.id)]);
  const left = players.filter((player) => !gone.has(player.id));
  if (left.length < 2) {
    const loserId = left[0]?.id ?? null;
    return { ...settled, phase: "finished", chinese: { ...settled.chinese!, out: [...gone] }, loserId,
      winnerIds: players.filter((player) => player.id !== loserId).map((player) => player.id) };
  }
  const starter = gone.has(turn) ? nextSeat(settled, turn, gone) : turn;
  return { ...settled, chinese: { ...settled.chinese!, out: [...gone] }, attackerId: starter,
    defenderId: nextSeat(settled, starter, gone) };
}

export function toChineseView(chinese: ChineseState): ChineseView {
  return {
    pile: [...chinese.pile],
    packs: Object.fromEntries(Object.entries(chinese.packs)
      .map(([id, triples]) => [id, { count: triples.length, next: triples[0]?.length ?? 0 }])),
    single: chinese.single,
    fast: chinese.fast,
    out: [...chinese.out],
  };
}
