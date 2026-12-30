import { describe, expect, it } from "vitest";
import { applyAction, createGameState, resolveRound, resolveTurnTimeout, toPlayerView } from "../../src/game/engine/state.js";
import type { Card, InitialDeal } from "../../src/game/engine/types.js";

const card = (id: string, suit: Card["suit"], rank: Card["rank"]): Card => ({ id, suit, rank });
const deal: InitialDeal = {
  players: [
    { playerId: "a", hand: [card("a6", "hearts", 6), card("a7", "clubs", 7)] },
    { playerId: "b", hand: [card("b7", "hearts", 7), card("b8", "clubs", 8)] },
    { playerId: "c", hand: [card("c6", "diamonds", 6)] },
  ],
  drawPile: [card("draw", "clubs", 10)],
  trumpCard: card("trump", "spades", 6),
  trumpSuit: "spades",
};

const start = () => createGameState(deal, {
  mode: "throw-in",
  attackerId: "a",
  defenderId: "b",
});

describe("authoritative game state", () => {
  it("starts an attack and removes the card from the attacker's hand", () => {
    const initial = start();
    const result = applyAction(initial, "a", { type: "attack", cardId: "a6" });
    expect(result.state.phase).toBe("defense");
    expect(result.state.table).toEqual([{ attack: deal.players[0]!.hand[0] }]);
    expect(result.state.players[0]!.hand.map((entry) => entry.id)).toEqual(["a7"]);
    expect(initial.players[0]!.hand).toHaveLength(2);
    expect(result.events[0]?.type).toBe("card-attacked");
  });

  it("rejects a wrong actor and a card not owned by the actor", () => {
    expect(() => applyAction(start(), "b", { type: "attack", cardId: "b7" })).toThrow();
    expect(() => applyAction(start(), "a", { type: "attack", cardId: "b7" })).toThrow();
  });

  it("allows legal defense and rejects an invalid defense", () => {
    const attacked = applyAction(start(), "a", { type: "attack", cardId: "a6" }).state;
    expect(() => applyAction(attacked, "b", { type: "defend", pairIndex: 0, cardId: "b8" })).toThrow();
    const defended = applyAction(attacked, "b", { type: "defend", pairIndex: 0, cardId: "b7" });
    expect(defended.state.table[0]?.defense?.id).toBe("b7");
  });

  it("allows rank-matched throw-ins and enforces the defender hand-size cap", () => {
    const attacked = applyAction(start(), "a", { type: "attack", cardId: "a6" }).state;
    const thrown = applyAction(attacked, "c", { type: "throw-in", cardId: "c6" });
    expect(thrown.state.table).toHaveLength(2);
    expect(() => applyAction(thrown.state, "a", { type: "throw-in", cardId: "a7" })).toThrow();
  });

  it("moves taken cards into the defender's hand and enters resolution", () => {
    const attacked = applyAction(start(), "a", { type: "attack", cardId: "a6" }).state;
    const taken = applyAction(attacked, "b", { type: "take" });
    expect(taken.state.phase).toBe("round-resolution");
    expect(taken.state.players.find((player) => player.id === "b")?.hand.map((entry) => entry.id))
      .toContain("a6");
    expect(taken.state.table).toHaveLength(0);
  });

  it("discards a fully defended attack and rejects premature completion", () => {
    const attacked = applyAction(start(), "a", { type: "attack", cardId: "a6" }).state;
    expect(() => applyAction(attacked, "b", { type: "finish-attack" })).toThrow();
    const defended = applyAction(attacked, "b", { type: "defend", pairIndex: 0, cardId: "b7" }).state;
    const finished = applyAction(defended, "b", { type: "finish-attack" });
    expect(finished.state.phase).toBe("round-resolution");
    expect(finished.state.discardPile.map((entry) => entry.id)).toEqual(["a6", "b7"]);
  });

  it("exposes only the requesting player's hand", () => {
    const view = toPlayerView(start(), "a");
    expect(view.you.hand.map((entry) => entry.id)).toEqual(["a6", "a7"]);
    expect(view.players.map((player) => player.handCount)).toEqual([2, 2, 1]);
    expect(view).not.toHaveProperty("drawPile");
    expect(view.players[1]).not.toHaveProperty("hand");
  });

  it("rejects unknown players", () => {
    expect(() => toPlayerView(start(), "intruder")).toThrow();
    expect(() => applyAction(start(), "intruder", { type: "take" })).toThrow();
  });
});


describe("complete round progression", () => {
  it("draws in attack order and rotates after a successful defense", () => {
    const attacked = applyAction(start(), "a", { type: "attack", cardId: "a6" }).state;
    const defended = applyAction(attacked, "b", { type: "defend", pairIndex: 0, cardId: "b7" }).state;
    const completed = applyAction(defended, "b", { type: "finish-attack" }).state;
    const result = resolveRound(completed);

    expect(result.state.phase).toBe("attack");
    expect(result.state.attackerId).toBe("b");
    expect(result.state.defenderId).toBe("c");
    expect(result.state.players.find((player) => player.id === "a")?.hand).toHaveLength(3);
    expect(result.state.trumpCardAvailable).toBe(false);
    expect(result.state.drawPile).toHaveLength(0);
    expect(result.events).toHaveLength(1);
    expect(result.events[0]?.type).toBe("cards-drawn");
  });

  it("starts the next attack after the player who took the cards", () => {
    const attacked = applyAction(start(), "a", { type: "attack", cardId: "a6" }).state;
    const taken = applyAction(attacked, "b", { type: "take" }).state;
    const result = resolveRound(taken);

    expect(result.state.attackerId).toBe("c");
    expect(result.state.defenderId).toBe("a");
    expect(result.state.players.find((player) => player.id === "b")?.hand).toHaveLength(3);
  });

  it("ends the game when the draw pile is empty and only one player has cards", () => {
    const initial = start();
    const terminal: typeof initial = {
      ...initial,
      phase: "round-resolution",
      drawPile: [],
      trumpCardAvailable: false,
      players: [
        { id: "a", hand: [], connected: true },
        { id: "b", hand: [], connected: true },
        { id: "c", hand: [card("last-card", "clubs", 9)], connected: true },
      ],
    };
    const result = resolveRound(terminal);
    expect(result.state.phase).toBe("finished");
    expect(result.state.loserId).toBe("c");
    expect(result.state.winnerIds).toEqual(["a", "b"]);
  });

  it("automatically makes the defender take the table after a timeout", () => {
    const attacked = applyAction(start(), "a", { type: "attack", cardId: "a6" }).state;
    const result = resolveTurnTimeout(attacked, "b");
    expect(result.state.phase).toBe("round-resolution");
    expect(result.state.players.find((player) => player.id === "b")?.hand.map((entry) => entry.id)).toContain("a6");
    expect(result.events.map((event) => event.type)).toEqual(["turn-timed-out", "defender-took"]);
  });

  it("skips an attacker whose attack timer expires", () => {
    const result = resolveTurnTimeout(start(), "a");
    expect(result.state.phase).toBe("attack");
    expect(result.state.attackerId).toBe("b");
    expect(result.state.defenderId).toBe("c");
    expect(result.events.map((event) => event.type)).toEqual(["turn-timed-out", "player-skipped"]);
  });

  it("skips a timed-out throw-in opportunity without changing the table", () => {
    const attacked = applyAction(start(), "a", { type: "attack", cardId: "a6" }).state;
    const result = resolveTurnTimeout(attacked, "c");
    expect(result.state).toBe(attacked);
    expect(result.state.table).toEqual(attacked.table);
    expect(result.events.map((event) => event.type)).toEqual(["turn-timed-out", "player-skipped"]);
  });

  it("rejects a timeout from a player who is not the attacker during attack phase", () => {
    expect(() => resolveTurnTimeout(start(), "c")).toThrow();
  });
  it("transfers an attack to the next player only in transfer mode", () => {
    const transferDeal: InitialDeal = {
      ...deal,
      players: [
        deal.players[0]!,
        { playerId: "b", hand: [card("b6", "clubs", 6), card("b8", "spades", 8)] },
        { playerId: "c", hand: [card("c6", "diamonds", 6), card("c7", "clubs", 7)] },
      ],
    };
    const game = createGameState(transferDeal, {
      mode: "transfer",
      attackerId: "a",
      defenderId: "b",
    });
    const attacked = applyAction(game, "a", { type: "attack", cardId: "a6" }).state;
    const transferred = applyAction(attacked, "b", { type: "transfer", cardId: "b6" });

    expect(transferred.state.attackerId).toBe("b");
    expect(transferred.state.defenderId).toBe("c");
    expect(transferred.state.table).toHaveLength(2);
    expect(transferred.events[0]?.type).toBe("attack-transferred");
  });
});

describe("transfer restrictions", () => {
  it("rejects transfer when any attack card has already been defended", () => {
    const transferDeal: InitialDeal = {
      players: [
        { playerId: "a", hand: [card("a6", "hearts", 6)] },
        { playerId: "b", hand: [card("b7", "hearts", 7), card("b6", "clubs", 6)] },
        {
          playerId: "c",
          hand: [
            card("c6", "diamonds", 6),
            card("c8", "clubs", 8),
            card("c10", "spades", 10),
            card("c9", "hearts", 9),
          ],
        },
      ],
      drawPile: [],
      trumpCard: card("trump", "spades", 6),
      trumpSuit: "spades",
    };

    const game = createGameState(transferDeal, {
      mode: "transfer",
      attackerId: "a",
      defenderId: "b",
      allowOtherPlayersThrowIn: true,
    });

    const attacked = applyAction(game, "a", {
      type: "attack",
      cardId: "a6",
    }).state;

    const thrownIn = applyAction(attacked, "c", {
      type: "throw-in",
      cardId: "c6",
    }).state;

    const partiallyDefended = applyAction(thrownIn, "b", {
      type: "defend",
      pairIndex: 0,
      cardId: "b7",
    }).state;

    expect(partiallyDefended.table).toHaveLength(2);
    expect(partiallyDefended.table[0]?.defense).toBeDefined();
    expect(partiallyDefended.table[1]?.defense).toBeUndefined();

    expect(() =>
      applyAction(partiallyDefended, "b", {
        type: "transfer",
        cardId: "b6",
      }),
    ).toThrow("An attack cannot be transferred after defense has started");
  });
});

describe("draw and take edge cases", () => {
  it("moves every attack and defense card to the defender when the table is taken", () => {
    const attacked = applyAction(start(), "a", { type: "attack", cardId: "a6" }).state;
    const thrownIn = applyAction(attacked, "c", { type: "throw-in", cardId: "c6" }).state;
    const defended = applyAction(thrownIn, "b", {
      type: "defend",
      pairIndex: 0,
      cardId: "b7",
    }).state;

    const taken = applyAction(defended, "b", { type: "take" });
    const defenderHand = taken.state.players.find((player) => player.id === "b")!.hand;

    expect(defenderHand.map((entry) => entry.id)).toEqual(["b8", "a6", "b7", "c6"]);
    expect(taken.events).toEqual([{
      type: "defender-took",
      playerId: "b",
      cards: [card("a6", "hearts", 6), card("b7", "hearts", 7), card("c6", "diamonds", 6)],
    }]);
  });

  it("draws the exposed trump only after the draw pile and follows post-take attack order", () => {
    const attacked = applyAction(start(), "a", { type: "attack", cardId: "a6" }).state;
    const taken = applyAction(attacked, "b", { type: "take" }).state;
    const resolved = resolveRound(taken);

    // The original attacker A has room for both remaining cards, so receives
    // the last draw-pile card first and then the exposed trump.
    expect(resolved.state.players.find((player) => player.id === "a")?.hand.map((entry) => entry.id))
      .toEqual(["a7", "draw", "trump"]);
    expect(resolved.state.players.find((player) => player.id === "b")?.hand.map((entry) => entry.id))
      .toEqual(["b7", "b8", "a6"]);
    expect(resolved.state.players.find((player) => player.id === "c")?.hand.map((entry) => entry.id))
      .toEqual(["c6"]);
    expect(resolved.state.drawPile).toHaveLength(0);
    expect(resolved.state.trumpCardAvailable).toBe(false);
    expect(resolved.events).toHaveLength(1);
    expect(resolved.events[0]).toMatchObject({
      type: "cards-drawn",
      playerId: "a",
      cards: [card("draw", "clubs", 10), card("trump", "spades", 6)],
    });
  });
});

