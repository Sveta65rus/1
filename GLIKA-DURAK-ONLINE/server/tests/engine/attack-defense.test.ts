import { describe, expect, it } from "vitest";
import { addLatePlayer, applyAction, removePlayer, resolveTurnTimeout, type GameState } from "../../src/game/engine/state.js";
import { card, game, handIds } from "../helpers/game.js";

const attack = (state: GameState, cardId: string) =>
  applyAction(state, state.attackerId, { type: "attack", cardId }).state;
const defend = (state: GameState, pairIndex: number, cardId: string) =>
  applyAction(state, state.defenderId, { type: "defend", pairIndex, cardId }).state;
const throwIn = (state: GameState, playerId: string, cardId: string) =>
  applyAction(state, playerId, { type: "throw-in", cardId }).state;

describe("attack", () => {
  it("cannot open a second attack while one is on the table", () => {
    const state = attack(game({ a: "h6 c6", b: "h7 h8" }), "h6");
    expect(() => applyAction(state, "a", { type: "attack", cardId: "c6" })).toThrow();
  });

  it("forbids the defender from throwing in", () => {
    const state = attack(game({ a: "h6", b: "c6 h8" }), "h6");
    expect(() => throwIn(state, "b", "c6")).toThrow(/defender/i);
  });

  it("honours the attacker-only throw-in room rule", () => {
    const state = attack(game({ a: "h6 c6", b: "h7 h8 h9", c: "d6" }, { allowOtherPlayersThrowIn: false }), "h6");
    expect(() => throwIn(state, "c", "d6")).toThrow();
    expect(throwIn(state, "a", "c6").table).toHaveLength(2);
  });

  it("allows a throw-in matching the rank of a defense card", () => {
    const state = defend(attack(game({ a: "h6 c9", b: "h9 h10" }), "h6"), 0, "h9");
    expect(throwIn(state, "a", "c9").table).toHaveLength(2);
  });

  it("enforces the room limit even when the defender holds more cards", () => {
    const state = attack(game({ a: "h6 c6 d6", b: "h7 h8 h9" }, { maxAttackCards: 2 }), "h6");
    expect(() => throwIn(throwIn(state, "a", "c6"), "a", "d6")).toThrow(/limit/i);
  });

  it("keeps the limit at the defender's hand size from the start of the attack", () => {
    let state = attack(game({ a: "h6 c6 c7", b: "h7 h8" }), "h6");
    state = defend(state, 0, "h7");
    state = throwIn(state, "a", "c7");
    expect(() => throwIn(state, "a", "c6")).toThrow(/limit/i);
  });
});

describe("defense", () => {
  it("rejects unknown pairs, covered pairs, foreign cards and non-defenders", () => {
    const state = attack(game({ a: "h6", b: "h7 h8", c: "h9" }), "h6");
    expect(() => defend(state, 1, "h7")).toThrow(/pair/i);
    expect(() => defend(state, 0, "h9")).toThrow();
    expect(() => applyAction(state, "c", { type: "defend", pairIndex: 0, cardId: "h9" })).toThrow();
    expect(() => defend(defend(state, 0, "h7"), 0, "h8")).toThrow();
  });

  it("covers several attack cards in any order, using a trump where needed", () => {
    let state = attack(game({ a: "h6 c6", b: "s7 h7 h8" }), "h6");
    state = throwIn(state, "a", "c6");
    state = defend(state, 1, "s7");
    state = defend(state, 0, "h7");
    expect(state.table.map((pair) => pair.defense?.id)).toEqual(["h7", "s7"]);
  });

  it("gives the defender every attack and defense card on take", () => {
    let state = attack(game({ a: "h6 c6", b: "h7 h8" }), "h6");
    state = throwIn(defend(state, 0, "h7"), "a", "c6");
    const taken = applyAction(state, "b", { type: "take" }).state;
    expect(handIds(taken, "b").sort()).toEqual(["c6", "h6", "h7", "h8"]);
    expect(taken.discardPile).toEqual([]);
  });

  it("accepts no further commands once the round is waiting for resolution", () => {
    const taken = applyAction(attack(game({ a: "h6 c6", b: "h7" }), "h6"), "b", { type: "take" }).state;
    expect(() => applyAction(taken, "a", { type: "throw-in", cardId: "c6" })).toThrow();
    expect(() => resolveTurnTimeout(taken, "a")).toThrow();
  });
});

describe("turn timeout", () => {
  it("moves the attack to the next seat", () => {
    const result = resolveTurnTimeout(game({ a: "h6", b: "h7", c: "h8" }), "a").state;
    expect([result.attackerId, result.defenderId]).toEqual(["b", "c"]);
  });

  it("skips players who already left the game", () => {
    const state = { ...game({ a: "h6", b: "h7", c: "h8", d: "h9" }, {}), trumpCardAvailable: false };
    const withoutB = {
      ...state,
      players: state.players.map((player) => player.id === "b" ? { ...player, hand: [] } : player),
    };
    const result = resolveTurnTimeout(withoutB, "a").state;
    expect([result.attackerId, result.defenderId]).toEqual(["c", "d"]);
    expect(result.defenderInitialHandSize).toBe(1);
    expect(card("h9")).toEqual(result.players[3]!.hand[0]);
  });
});

describe("бито", () => {
  const beaten = () => defend(attack(game({ a: "h6 c9", b: "h7 h8", c: "d9 d10" }), "h6"), 0, "h7");

  it("is said by the attacker, not by the defender or a bystander", () => {
    for (const id of ["b", "c"]) {
      expect(() => applyAction(beaten(), id, { type: "finish-attack" })).toThrow(/attacker/i);
    }
    expect(applyAction(beaten(), "a", { type: "finish-attack" }).state.phase).toBe("round-resolution");
  });

  it.each(["a", "b"])("ends the round when the turn of %s expires, without a take", (id) => {
    const result = resolveTurnTimeout(beaten(), id);
    expect(result.events.map((event) => event.type)).toEqual(["turn-timed-out", "attack-finished"]);
    expect(handIds(result.state, "b")).toEqual(["h8"]);
  });
});

describe("late players", () => {
  const running = () => attack(game({ a: "h6 c9", b: "h7 h8" }, { drawPile: "d6 d7 d8 d9 d10 d11 d12" }), "h6");

  it("sit after the last player with six cards and do not disturb the turn", () => {
    const state = addLatePlayer(running(), "c");
    expect(state.players.map((player) => player.id)).toEqual(["a", "b", "c"]);
    expect(handIds(state, "c")).toEqual(["d7", "d8", "d9", "d10", "d11", "d12"]);
    expect(state.drawPile.map((entry) => entry.id)).toEqual(["d6"]);
    expect([state.attackerId, state.defenderId, state.phase]).toEqual(["a", "b", "defense"]);
    expect(addLatePlayer(state, "c")).toBe(state);
  });

  it("are refused when the deck cannot fill a hand", () => {
    expect(() => addLatePlayer(addLatePlayer(running(), "c"), "d")).toThrow(/no longer/);
  });
});

describe("leaving a running game", () => {
  const three = () => attack(game({ a: "h6 c9", b: "h7 h8", c: "d9 d10" }, { drawPile: "d6 d7" }), "h6");
  const count = (state: GameState) => state.players.reduce((sum, player) => sum + player.hand.length, 0)
    + state.discardPile.length + state.table.length;

  it("starts a new round when the attacker or defender leaves", () => {
    const noAttacker = removePlayer(three(), "a");
    expect(noAttacker).toMatchObject({ phase: "attack", attackerId: "b", defenderId: "c", table: [] });
    const noDefender = removePlayer(three(), "b");
    expect(noDefender).toMatchObject({ phase: "attack", attackerId: "a", defenderId: "c", table: [] });
    expect([count(noAttacker), count(noDefender)]).toEqual([count(three()), count(three())]);
  });

  it("leaves the round alone when a bystander leaves", () => {
    const state = removePlayer(three(), "c");
    expect(state).toMatchObject({ phase: "defense", attackerId: "a", defenderId: "b" });
    expect(state.table).toHaveLength(1);
  });

  it("gives the win to the one who stays", () => {
    const state = removePlayer(removePlayer(three(), "c"), "a");
    expect(state).toMatchObject({ phase: "finished", loserId: "a", winnerIds: ["b"] });
    expect(removePlayer(state, "b")).toBe(state);
  });
});
