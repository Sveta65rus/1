import { useEffect, useState } from "react";
import type { DurakConnection, DurakPlayerView } from "./durak-client";
import { Brand, Card, CardBack, SUIT_NAME, SUIT_SIGN, cardName } from "./ui";

export type Action = Parameters<DurakConnection["action"]>[0];

function useSecondsLeft(deadlineAt: number | null) {
  const [now, setNow] = useState(Date.now());
  useEffect(() => {
    const timer = window.setInterval(() => setNow(Date.now()), 500);
    return () => window.clearInterval(timer);
  }, []);
  return deadlineAt === null ? null : Math.max(0, Math.ceil((deadlineAt - now) / 1000));
}

export function Table({ view, online, demo, notice, deadline, onAction, onExit, onReconnect }: {
  view: DurakPlayerView;
  online: boolean;
  demo: boolean;
  notice: string;
  deadline: { playerId: string; deadlineAt: number } | null;
  onAction: (action: Action) => void;
  onExit: () => void;
  onReconnect: () => void;
}) {
  const [selected, setSelected] = useState<string | null>(null);
  const me = view.you.id;
  const seat = view.players.findIndex((player) => player.id === me);
  // соперники по кругу, начиная со следующего за мной
  const others = view.players.slice(seat + 1).concat(view.players.slice(0, seat));
  const playing = view.phase === "attack" || view.phase === "defense";
  const attacking = view.attackerId === me;
  const defending = view.defenderId === me;
  const open = view.table.findIndex((pair) => !pair.defense);
  const chosen = view.you.hand.some((card) => card.id === selected) ? selected : null;
  const hand = [...view.you.hand].sort((a, b) =>
    Number(a.suit === view.trumpSuit) - Number(b.suit === view.trumpSuit) || a.suit.localeCompare(b.suit) || a.rank - b.rank);
  const seconds = useSecondsLeft(playing && deadline ? deadline.deadlineAt : null);
  const nameOf = (id: string) => id === me ? "Вы" : `Игрок ${view.players.findIndex((player) => player.id === id) + 1}`;

  const send = (action: Action) => { setSelected(null); onAction(action); };
  const canPlay = !demo && online && chosen !== null && (
    (view.phase === "attack" && attacking) ||
    (view.phase === "defense" && (!defending || open >= 0)));
  const play = (pairIndex = open) => {
    if (!chosen) return;
    if (view.phase === "attack") send({ type: "attack", cardId: chosen });
    else if (defending) send({ type: "defend", pairIndex, cardId: chosen });
    else send({ type: "throw-in", cardId: chosen });
  };
  const playLabel = view.phase === "attack" ? "Ходить" : defending ? "Побить" : "Подкинуть";

  const status = view.phase === "finished" ? "Партия окончена"
    : view.phase === "attack" ? (attacking ? "Ваш ход" : `Ходит ${nameOf(view.attackerId).toLowerCase()}`)
    : defending ? (open >= 0 ? "Отбивайтесь" : "Всё побито")
    : `Отбивается ${nameOf(view.defenderId).toLowerCase()} — можно подкинуть`;

  return <main className="page table-page">
    <header className="topbar">
      <Brand onClick={onExit} />
      <span className={`chip ${online ? "live" : "off"}`}>{demo ? "Пример стола" : online ? "В сети" : "Нет связи"}</span>
      <button type="button" className="btn small" onClick={onExit}>Выйти</button>
    </header>

    <section className="opponents">
      {others.map((player) => <div key={player.id}
        className={`seat ${player.id === view.attackerId ? "attacks" : ""} ${player.id === view.defenderId ? "defends" : ""} ${player.connected ? "" : "away"}`}>
        <div className="backs">{Array.from({ length: Math.min(player.handCount, 6) }, (_, index) => <CardBack key={index} />)}</div>
        <b>{nameOf(player.id)} · {player.handCount}</b>
        <small>{!player.connected ? "отключился" : player.id === view.attackerId ? "ходит" : player.id === view.defenderId ? "отбивается" : "ждёт"}</small>
      </div>)}
    </section>

    <section className="felt">
      <img className="felt-butterfly" src="/butterfly.webp" alt="" />
      <div className="deck">
        <div className="deck-cards">
          {view.trumpCardAvailable && <Card card={view.trumpCard} className="trump" />}
          {view.drawPileCount > (view.trumpCardAvailable ? 1 : 0) && <CardBack className="stack" />}
        </div>
        <span>{view.drawPileCount ? `в колоде ${view.drawPileCount}` : "колода пуста"}</span>
        <span className={`trump-name ${view.trumpSuit}`}>козырь {SUIT_SIGN[view.trumpSuit]} {SUIT_NAME[view.trumpSuit]}</span>
      </div>
      <div className="pairs">
        {view.table.length === 0 && view.phase !== "finished" && <p className="empty">Стол свободен</p>}
        {view.table.map((pair, index) => {
          const target = defending && chosen !== null && !pair.defense && !demo;
          return <button type="button" key={pair.attack.id} className={`pair ${target ? "target" : ""}`}
            disabled={!target} onClick={() => play(index)}
            aria-label={target ? `Побить карту: ${cardName(pair.attack)}` : cardName(pair.attack)}>
            <Card card={pair.attack} />
            {pair.defense && <Card card={pair.defense} className="cover" />}
          </button>;
        })}
      </div>
    </section>

    <section className="turn">
      <div>
        <strong>{status}</strong>
        <small>{notice}</small>
      </div>
      {seconds !== null && <span className={`timer ${seconds <= 10 ? "hurry" : ""} ${deadline?.playerId === me ? "mine" : ""}`}>{seconds}</span>}
    </section>

    <section className="hand" style={{ "--count": hand.length } as React.CSSProperties}>
      {hand.map((card) => <button type="button" key={card.id}
        className={`hand-card ${chosen === card.id ? "selected" : ""} ${card.suit === view.trumpSuit ? "is-trump" : ""}`}
        aria-pressed={chosen === card.id} onClick={() => setSelected(chosen === card.id ? null : card.id)}>
        <Card card={card} />
      </button>)}
    </section>

    <div className="actions">
      {!online && !demo && <button type="button" className="btn primary" onClick={onReconnect}>Переподключиться</button>}
      {defending && view.phase === "defense" && <>
        <button type="button" className="btn" disabled={!online || demo} onClick={() => send({ type: "take" })}>Беру</button>
        <button type="button" className="btn" disabled={!online || demo || open >= 0} onClick={() => send({ type: "finish-attack" })}>Бито</button>
      </>}
      {(view.phase === "defense" || (view.phase === "attack" && attacking)) && <button type="button" className="btn primary" disabled={!canPlay} onClick={() => play()}>{playLabel}</button>}
    </div>

    {view.phase === "finished" && <div className="overlay">
      <div className="dialog result">
        <img src="/butterfly.webp" alt="" />
        <h2>{view.loserId === me ? "Вы остались в дураках" : view.loserId === null ? "Ничья" : "Победа!"}</h2>
        <button type="button" className="btn primary" onClick={onExit}>В лобби</button>
      </div>
    </div>}
  </main>;
}
