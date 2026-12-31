import { describe, expect, it } from "vitest";
import { createInitialDeal } from "../../src/game/engine/deal.js";
import {
  applyAction,
  createGameState,
  resolveRound,
  resolveTurnTimeout,
  type GameAction,
  type GameState,
} from "../../src/game/engine/state.js";
import { game, handIds } from "../helpers/game.js";

/** a attacks with attackId; b beats it with defenseId or takes. */
function playRound(state: GameState, attackId: string, defenseId?: string) {
  let next = applyAction(state, state.attackerId, { type: "attack", cardId: attackId }).state;
  if (defenseId) {
    next = applyAction(next, next.defenderId, { type: "defend", pairIndex: 0, cardId: defenseId }).state;
    next = applyAction(next, next.defenderId, { type: "finish-attack" }).state;
  } else {
    next = applyAction(next, next.defenderId, { type: "take" }).state;
  }
  return resolveRound(next);
}

describe("drawing", () => {
  it("tops hands up to six and leaves the rest of the deck", () => {
    const state = game(
      { a: "h6 d6 d7 d8 d9 d10", b: "h7 c6 c7 c8 c9 c10" },
      { drawPile: "h9 h10 h11 h12" },
    );
    const { state: next } = playRound(state, "h6", "h7");
    expect(handIds(next, "a")).toHaveLength(6);
    expect(handIds(next, "b")).toHaveLength(6);
    expect(next.drawPile.map((entry) => entry.id)).toEqual(["h9", "h10"]);
    expect(next.trumpCardAvailable).toBe(true);
  });

  it("does not draw for a player who already holds six or more", () => {
    const state = game({ a: "h6 d6 d7 d8 d9 d10", b: "h7 c6 c7 c8 c9 c10" }, { drawPile: "h9" });
    const { state: next } = playRound(state, "h6");
    expect(handIds(next, "b")).toHaveLength(7);
    expect(handIds(next, "a")).toContain("h9");
  });

  it("keeps playing without drawing once the deck is gone", () => {
    const state = { ...game({ a: "h6 d6", b: "h7 d7" }), trumpCardAvailable: false };
    const { state: next, events } = playRound(state, "h6", "h7");
    expect(events).toEqual([]);
    expect([handIds(next, "a"), handIds(next, "b")]).toEqual([["d6"], ["d7"]]);
    expect(next).toMatchObject({ phase: "attack", attackerId: "b", defenderId: "a" });
  });
});

describe("victory and defeat", () => {
  const emptyDeck = (hands: Record<string, string>) => ({ ...game(hands), trumpCardAvailable: false });

  it("names the last player holding cards as the loser", () => {
    const { state } = playRound(emptyDeck({ a: "h6", b: "h7 d7" }), "h6", "h7");
    expect(state).toMatchObject({ phase: "finished", winnerIds: ["a"], loserId: "b" });
  });

  it("is a draw when the last two players empty their hands together", () => {
    const { state } = playRound(emptyDeck({ a: "h6", b: "h7" }), "h6", "h7");
    expect(state).toMatchObject({ phase: "finished", winnerIds: ["a", "b"], loserId: null });
  });

  it("makes the defender who takes the last attack the loser", () => {
    const { state } = playRound(emptyDeck({ a: "h6", b: "d7" }), "h6");
    expect(state).toMatchObject({ phase: "finished", winnerIds: ["a"], loserId: "b" });
  });

  it("does not finish while the deck can still refill a winner's hand", () => {
    const { state } = playRound(game({ a: "h6", b: "h7 d7" }), "h6", "h7");
    expect(state.phase).toBe("attack");
    expect(state.loserId).toBeNull();
  });

  it("skips a player who went out and continues with the rest", () => {
    const { state } = playRound(emptyDeck({ a: "h6", b: "h7 d7", c: "c8 c9" }), "h6", "h7");
    expect(state).toMatchObject({ phase: "attack", attackerId: "b", defenderId: "c" });
  });

  it("accepts nothing after the game is over", () => {
    const { state } = playRound(emptyDeck({ a: "h6", b: "h7 d7" }), "h6", "h7");
    expect(() => applyAction(state, "b", { type: "attack", cardId: "d7" })).toThrow();
    expect(() => resolveTurnTimeout(state, "b")).toThrow();
    expect(() => resolveRound(state)).toThrow();
  });
});

// Тысячи случайных партий: карты не теряются и не двоятся, партия всегда заканчивается.
describe("random full games", () => {
  function seeded(seed: number) {
    let value = seed;
    return { nextInt: (max: number) => (value = (value * 48271) % 2147483647) % max };
  }

  function legalMoves(state: GameState): Array<() => GameState> {
    const moves: Array<() => GameState> = [];
    for (const player of state.players) {
      const actions: GameAction[] = [{ type: "take" }, { type: "finish-attack" }];
      for (const { id } of player.hand) {
        actions.push({ type: "attack", cardId: id }, { type: "throw-in", cardId: id }, { type: "transfer", cardId: id });
        state.table.forEach((_, pairIndex) => actions.push({ type: "defend", pairIndex, cardId: id }));
      }
      for (const action of actions) {
        try {
          const next = applyAction(state, player.id, action).state;
          moves.push(() => next);
        } catch { /* illegal move */ }
      }
    }
    return moves;
  }

  it.each(["throw-in", "transfer"] as const)("terminate and conserve 36 cards in %s mode", (mode) => {
    for (let seed = 1; seed <= 200; seed += 1) {
      const random = seeded(seed);
      const ids = ["a", "b", "c", "d", "e", "f"].slice(0, 2 + (seed % 5));
      let state = createGameState(createInitialDeal(ids, random), { mode, attackerId: "a", defenderId: "b" });
      let steps = 0;
      while (state.phase !== "finished") {
        expect((steps += 1), `seed ${seed} did not finish`).toBeLessThan(3_000);
        if (state.phase === "round-resolution") {
          state = resolveRound(state).state;
        } else {
          const moves = legalMoves(state);
          const actor = state.phase === "attack" ? state.attackerId : state.defenderId;
          state = random.nextInt(20) === 0 || moves.length === 0
            ? resolveTurnTimeout(state, actor).state
            : moves[random.nextInt(moves.length)]!();
        }
        const all = [
          ...state.players.flatMap((player) => player.hand),
          ...state.drawPile,
          ...(state.trumpCardAvailable ? [state.trumpCard] : []),
          ...state.discardPile,
          ...state.table.flatMap((pair) => pair.defense ? [pair.attack, pair.defense] : [pair.attack]),
        ];
        expect(new Set(all.map((entry) => entry.id)).size, `seed ${seed}`).toBe(36);
        expect(all.length, `seed ${seed}`).toBe(36);
        if (state.phase === "attack" || state.phase === "defense") {
          for (const id of [state.attackerId, state.defenderId]) {
            if (state.phase === "attack") {
              expect(handIds(state, id).length, `seed ${seed}: ${id} is out but has the turn`).toBeGreaterThan(0);
            }
          }
        }
      }
    }
  }, 60_000);
});
