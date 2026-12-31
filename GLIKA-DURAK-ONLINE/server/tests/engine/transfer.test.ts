import { describe, expect, it } from "vitest";
import { applyAction, resolveRound, type GameState } from "../../src/game/engine/state.js";
import { game, handIds } from "../helpers/game.js";

const attack = (state: GameState, cardId: string) =>
  applyAction(state, state.attackerId, { type: "attack", cardId }).state;
const transfer = (state: GameState, cardId: string) =>
  applyAction(state, state.defenderId, { type: "transfer", cardId }).state;
const transferGame = (hands: Record<string, string>, maxAttackCards?: number) =>
  game(hands, { mode: "transfer", ...(maxAttackCards === undefined ? {} : { maxAttackCards }) });

describe("transfer Durak", () => {
  it("passes the attack to the next player", () => {
    const initial = attack(transferGame({ a: "h6 h9", b: "c6 h8", c: "d9 d10" }), "h6");
    const result = applyAction(initial, "b", { type: "transfer", cardId: "c6" });
    expect(result.state).toMatchObject({ phase: "defense", attackerId: "b", defenderId: "c", defenderInitialHandSize: 2 });
    expect(result.state.table.map((pair) => pair.attack.id)).toEqual(["h6", "c6"]);
    expect(handIds(result.state, "b")).toEqual(["h8"]);
    expect(result.events).toMatchObject([{ type: "attack-transferred", fromPlayerId: "b", toPlayerId: "c" }]);
  });

  it("allows a chain of transfers", () => {
    let state = attack(transferGame({ a: "h6 h9 h10", b: "c6 h8", c: "d6 d9 d10", d: "h11 h12 h13" }), "h6");
    state = transfer(transfer(state, "c6"), "d6");
    expect(state).toMatchObject({ attackerId: "c", defenderId: "d" });
    expect(state.table).toHaveLength(3);
  });

  it("transfers back to the first attacker in a two-player game", () => {
    const state = transfer(attack(transferGame({ a: "h6 h9 h10", b: "c6 h8" }), "h6"), "c6");
    expect(state).toMatchObject({ attackerId: "b", defenderId: "a" });
  });

  // Утверждённое правило: одна побитая карта запрещает перевод всей атаки.
  it("forbids transferring the whole attack once any card is beaten", () => {
    let state = attack(transferGame({ a: "h6 c6 h9", b: "h7 d6 h8", c: "d9 d10 d11 d12" }), "h6");
    state = applyAction(state, "a", { type: "throw-in", cardId: "c6" }).state;
    state = applyAction(state, "b", { type: "defend", pairIndex: 0, cardId: "h7" }).state;
    expect(state.table[1]!.defense).toBeUndefined();
    expect(() => transfer(state, "d6")).toThrow(/after defense has started/i);
    expect(handIds(state, "b")).toEqual(["d6", "h8"]);
  });

  it("still forbids it when the beaten card is not the first one", () => {
    let state = attack(transferGame({ a: "h6 c6", b: "c7 d6 h8", c: "d9 d10 d11 d12" }), "h6");
    state = applyAction(state, "a", { type: "throw-in", cardId: "c6" }).state;
    state = applyAction(state, "b", { type: "defend", pairIndex: 1, cardId: "c7" }).state;
    expect(() => transfer(state, "d6")).toThrow(/after defense has started/i);
  });

  it("is disabled in throw-in mode", () => {
    const state = attack(game({ a: "h6", b: "c6 h8", c: "d9 d10" }), "h6");
    expect(() => transfer(state, "c6")).toThrow(/disabled/i);
  });

  it("rejects a wrong rank, a card not held, and anyone but the defender", () => {
    const state = attack(transferGame({ a: "h6 d6", b: "c7 h8", c: "s9 d10" }), "h6");
    expect(() => transfer(state, "c7")).toThrow();
    expect(() => transfer(state, "d6")).toThrow();
    expect(() => applyAction(state, "a", { type: "transfer", cardId: "d6" })).toThrow();
  });

  it("requires the next defender to hold enough cards, and respects the room limit", () => {
    const short = attack(transferGame({ a: "h6 h9", b: "c6 h8", c: "d9" }), "h6");
    expect(() => transfer(short, "c6")).toThrow(/enough cards/i);
    const limited = attack(transferGame({ a: "h6 h9", b: "c6 h8", c: "d9 d10 d11" }, 1), "h6");
    expect(() => transfer(limited, "c6")).toThrow(/enough cards/i);
  });

  it("skips a player who is already out of the game", () => {
    const base = attack(transferGame({ a: "h6 h9 h10", b: "c6 h8", c: "d9", d: "h11 h12" }), "h6");
    const state = {
      ...base,
      trumpCardAvailable: false,
      players: base.players.map((player) => player.id === "c" ? { ...player, hand: [] } : player),
    };
    expect(transfer(state, "c6").defenderId).toBe("d");
  });

  it("lets the new defender take, and the turn passes beyond them", () => {
    const state = transfer(attack(transferGame({ a: "h6 h9", b: "c6 h8", c: "d9 d10" }), "h6"), "c6");
    const resolved = resolveRound(applyAction(state, "c", { type: "take" }).state).state;
    expect(handIds(resolved, "c")).toEqual(expect.arrayContaining(["h6", "c6"]));
    expect([resolved.attackerId, resolved.defenderId]).toEqual(["a", "b"]);
  });
});
