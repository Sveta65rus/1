import { describe, expect, it } from "vitest";
import {
  applyAction, removePlayer, resolveTurnTimeout, toPlayerView,
  type GameState,
} from "../../src/game/engine/state.js";
import { chineseBeats, chineseBeats as beats, createChineseGame, createChineseGame as create } from "../../src/game/engine/chinese.js";
import type { Card, Rank, Suit } from "../../src/game/engine/types.js";
import type { ChineseState } from "../../src/game/engine/chinese.js";

const SUITS: Record<string, Suit> = { c: "clubs", d: "diamonds", h: "hearts", s: "spades" };
const card = (code: string): Card => ({ id: code, suit: SUITS[code[0]!]!, rank: Number(code.slice(1)) as Rank });
const cards = (codes: string): Card[] => codes.split(" ").filter(Boolean).map(card);
const ids = (list: readonly Card[]) => list.map((entry) => entry.id).join(" ");

function game(hands: Record<string, string>, options: {
  pile?: string; deck?: string; packs?: Record<string, string[]>; single?: boolean; fast?: boolean; turn?: string;
} = {}): GameState {
  const players = Object.keys(hands);
  const base = create(players, { packs: 0, single: false, fast: false });
  const chinese: ChineseState = {
    pile: cards(options.pile ?? ""),
    packs: Object.fromEntries(players.map((id) => [id, (options.packs?.[id] ?? []).map(cards)])),
    single: options.single ?? false,
    fast: options.fast ?? false,
    out: [],
  };
  return {
    ...base,
    players: players.map((id) => ({ id, hand: cards(hands[id]!), connected: true })),
    drawPile: cards(options.deck ?? ""),
    attackerId: options.turn ?? players[0]!,
    defenderId: players[1]!,
    chinese,
  };
}
const play = (state: GameState, who: string, ...cardIds: string[]) => applyAction(state, who, { type: "play", cardIds }).state;
const handOf = (state: GameState, id: string) => ids(state.players.find((player) => player.id === id)!.hand);

describe("Chinese Durak", () => {
  it("beats by the mode's own trump rules", () => {
    expect(beats(card("s7"), card("s6"))).toBe(true);
    expect(beats(card("d6"), card("h14"))).toBe(true);
    expect(beats(card("d14"), card("c6"))).toBe(false);
    expect(beats(card("s12"), card("d14"))).toBe(true);
    expect(beats(card("s12"), card("c14"))).toBe(true);
    expect(beats(card("h14"), card("s6"))).toBe(false);
  });

  it("deals three cards and hidden triples without losing a card", () => {
    const state = createChineseGame(["a", "b", "c", "d"], { packs: 2, single: false, fast: false });
    const all = [
      ...state.players.flatMap((player) => player.hand),
      ...Object.values(state.chinese!.packs).flat(2),
      ...state.drawPile,
    ];
    expect(new Set(all.map((entry) => entry.id)).size).toBe(36);
    expect(state.players.every((player) => player.hand.length === 3)).toBe(true);
    expect(JSON.stringify(toPlayerView(state, "a"))).not.toContain(state.chinese!.packs["a"]![0]![0]!.id + '"');
    expect(toPlayerView(state, "a").chinese!.packs["b"]).toEqual({ count: 2, next: 3 });
  });

  it("discards the pile once it is as large as the circle and lets the last player lead", () => {
    let state = game({ a: "s6 h6 h7", b: "s7 h8 h9" });
    state = play(state, "a", "s6");
    expect(state.attackerId).toBe("b");
    expect(() => play(state, "b", "h8")).toThrow();
    state = play(state, "b", "s7");
    expect(state.chinese!.pile).toEqual([]);
    expect(ids(state.discardPile)).toBe("s6 s7");
    expect(state.attackerId).toBe("b");
  });

  it("takes only the bottom card", () => {
    let state = game({ a: "s9 h6", b: "h7 h8", c: "h9 h10" });
    state = play(state, "a", "s9");
    state = applyAction(state, "b", { type: "take" }).state;
    expect(handOf(state, "b")).toBe("h7 h8 s9");
    expect(state.attackerId).toBe("c");
    expect(() => applyAction(state, "c", { type: "take" })).toThrow();
  });

  it("sends the queen of spades straight to the discard pile", () => {
    const state = play(game({ a: "s12 h6", b: "h7 h8", c: "h9 h10" }), "a", "s12");
    expect(ids(state.discardPile)).toBe("s12");
    expect(state.attackerId).toBe("a");
  });

  it("plays runs and slips cards under the pile in the fast game only", () => {
    const hands = { a: "h7 h8 s6", b: "c6 c7", c: "c8 c9" };
    expect(() => play(game(hands), "a", "h7", "h8")).toThrow();
    const run = play(game(hands, { fast: true }), "a", "h8", "h7");
    expect(ids(run.chinese!.pile)).toBe("h7 h8");
    const under = applyAction(game(hands, { fast: true, pile: "h9" }), "a", { type: "under", cardIds: ["h7", "h8"] }).state;
    expect(ids(under.discardPile)).toBe("h7 h8 h9");
    expect(() => applyAction(game(hands, { fast: true, pile: "h10" }), "a", { type: "under", cardIds: ["h8"] })).toThrow();
  });

  it("takes the next triple into the hand once hand and deck are empty", () => {
    const state = play(game({ a: "s6", b: "h7 h8" }, { packs: { a: ["d6 d7 d8"] } }), "a", "s6");
    expect(handOf(state, "a")).toBe("d6 d7 d8");
  });

  it("opens a face-down card and keeps it with the bottom card when it does not beat", () => {
    const state = game({ a: "", b: "h7 h8" }, { single: true, pile: "s14", packs: { a: ["h6 h9 h10"] } });
    const after = applyAction(state, "a", { type: "blind", index: 1 }).state;
    expect(handOf(after, "a")).toBe("h9 s14");
    expect(toPlayerView(after, "b").chinese!.packs["a"]).toEqual({ count: 1, next: 2 });
  });

  it("finishes when one player is left with cards", () => {
    let state = game({ a: "s6", b: "s7 h8" });
    state = play(state, "a", "s6");
    expect(state.phase).toBe("attack");
    state = play(state, "b", "s7");
    expect(state.phase).toBe("finished");
    expect(state.loserId).toBe("b");
    expect(state.winnerIds).toEqual(["a"]);
  });

  it("acts for a player whose time is up", () => {
    const lead = resolveTurnTimeout(game({ a: "d6 h14", b: "h7" }), "a").state;
    expect(ids(lead.chinese!.pile)).toBe("h14");
    const taken = resolveTurnTimeout(lead, "b").state;
    expect(handOf(taken, "b")).toBe("h7 h14");
  });

  it("shrinks the circle when a player leaves", () => {
    let state = game({ a: "s9 h6", b: "s10 h7", c: "h9 h10" });
    state = play(state, "a", "s9");
    state = play(state, "b", "s10");
    const left = removePlayer(state, "c");
    expect(left.chinese!.pile).toEqual([]);
    expect(left.attackerId).toBe("a");
    expect(left.players.map((player) => player.id)).toEqual(["a", "b"]);
  });

  it("always reaches the end without losing cards", () => {
    let seed = 7;
    const random = { nextInt: (max: number) => { seed = (seed * 48271) % 2147483647; return seed % max; } };
    for (let round = 0; round < 300; round += 1) {
      const players = ["a", "b", "c", "d"].slice(0, 2 + random.nextInt(3));
      let state = createChineseGame(players, {
        packs: random.nextInt(3) as 0 | 1 | 2, single: random.nextInt(2) === 0, fast: random.nextInt(2) === 0,
      }, random);
      let steps = 0;
      while (state.phase !== "finished" && steps < 5000) {
        const id = state.attackerId;
        const { pile, packs } = state.chinese!;
        const hand = state.players.find((player) => player.id === id)!.hand;
        const top = pile[pile.length - 1];
        const playable = hand.filter((entry) => !top || chineseBeats(entry, top));
        if (hand.length === 0 && packs[id]!.length > 0) {
          state = applyAction(state, id, { type: "blind", index: 0 }).state;
        } else if (playable.length > 0 && (pile.length === 0 || random.nextInt(8) > 0)) {
          state = play(state, id, playable[random.nextInt(playable.length)]!.id);
        } else {
          state = applyAction(state, id, { type: "take" }).state;
        }
        if (random.nextInt(400) === 0 && state.phase !== "finished" && state.players.length > 2) {
          state = removePlayer(state, state.players[random.nextInt(state.players.length)]!.id);
        }
        const total = state.players.reduce((sum, player) => sum + player.hand.length, 0)
          + Object.values(state.chinese!.packs).flat(2).length
          + state.drawPile.length + state.chinese!.pile.length + state.discardPile.length;
        expect(total).toBe(36);
        steps += 1;
      }
      expect(state.phase).toBe("finished");
    }
  });
});
