import { describe, expect, it } from "vitest";
import { applyAction, removePlayer, resolveTurnTimeout, toPlayerView, type GameState } from "../../src/game/engine/state.js";
import { game } from "../helpers/game.js";

const withChance = (hands: Record<string, string>): GameState => {
  const state = game(hands, { drawPile: "d6 d7 d8 d9" });
  return { ...state, rules: { ...state.rules, lastChance: true } };
};
const attack = (state: GameState, cardId: string) => applyAction(state, "a", { type: "attack", cardId }).state;
const throwIn = (state: GameState, who: string, cardId: string) => applyAction(state, who, { type: "throw-in", cardId }).state;
const hand = (state: GameState, id: string) => state.players.find((player) => player.id === id)!.hand.map((card) => card.id).join(" ");

describe("last chance to throw in", () => {
  it("lets cards be added after the defender says take, then hands over everything", () => {
    let state = attack(withChance({ a: "h6 c6 s9", b: "h7 h8 h9" }), "h6");
    state = applyAction(state, "b", { type: "take" }).state;
    expect(state.phase).toBe("defense");
    expect(toPlayerView(state, "a").closing).toBe("take");
    expect(() => applyAction(state, "b", { type: "defend", pairIndex: 0, cardId: "h7" })).toThrow();
    expect(() => applyAction(state, "a", { type: "finish-attack" })).toThrow();
    state = throwIn(state, "a", "c6");
    expect(state.closing).toBe("take");
    const done = resolveTurnTimeout(state, "b").state;
    expect(done.phase).toBe("round-resolution");
    expect(done.closing).toBeUndefined();
    expect(hand(done, "b")).toBe("h7 h8 h9 h6 c6");
  });

  it("takes at once when the limit is reached", () => {
    let state = attack(withChance({ a: "h6 c6", b: "h7 h8" }), "h6");
    state = applyAction(state, "b", { type: "take" }).state;
    state = throwIn(state, "a", "c6");
    expect(state.phase).toBe("round-resolution");
    expect(hand(state, "b")).toBe("h7 h8 h6 c6");
  });

  it("gives the other players a chance after bito and reopens the defence", () => {
    let state = attack(withChance({ a: "h6 s9", b: "h7 h8 c10", c: "c7 s10" }), "h6");
    state = applyAction(state, "b", { type: "defend", pairIndex: 0, cardId: "h7" }).state;
    state = applyAction(state, "a", { type: "finish-attack" }).state;
    expect(state.closing).toBe("bito");
    expect(() => throwIn(state, "a", "s9")).toThrow();
    const reopened = throwIn(state, "c", "c7");
    expect(reopened.closing).toBeUndefined();
    expect(applyAction(reopened, "b", { type: "defend", pairIndex: 1, cardId: "c10" }).state.table[1]!.defense!.id).toBe("c10");
    const done = resolveTurnTimeout(state, "b").state;
    expect(done.phase).toBe("round-resolution");
    expect(done.discardPile).toHaveLength(2);
  });

  it("ends a two-player bito at once", () => {
    let state = attack(withChance({ a: "h6 s9", b: "h7 h8" }), "h6");
    state = applyAction(state, "b", { type: "defend", pairIndex: 0, cardId: "h7" }).state;
    expect(applyAction(state, "a", { type: "finish-attack" }).state.phase).toBe("round-resolution");
  });

  it("forgets the closing round when the defender leaves", () => {
    let state = attack(withChance({ a: "h6 c6", b: "h7 h8", c: "c7 s10" }), "h6");
    state = applyAction(state, "b", { type: "take" }).state;
    expect(removePlayer(state, "b").closing).toBeUndefined();
  });
});
