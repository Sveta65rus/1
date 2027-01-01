import { useEffect, useRef, useState } from "react";
import type { DurakCard, DurakConnection, DurakPlayerView } from "./durak-client";
import { Brand, Card, CardBack, SUIT_NAME, SUIT_SIGN, cardName } from "./ui";
import { unlockSound, warnTurnEnd } from "./sound";
import { Coins, EMOJI, SMILEY_PRICE, STICKERS, SmileyFace, type Smiley } from "./smileys";

export type Action = Parameters<DurakConnection["action"]>[0];

const beats = (attack: DurakCard, card: DurakCard, trumps: string[]) =>
  attack.suit === card.suit ? card.rank > attack.rank : trumps.includes(card.suit) && !trumps.includes(attack.suit);

/* Китайский дурак: козырь всегда бубны, трефы бьются только трефами, дама пик бьёт всё. */
const chineseBeats = (card: DurakCard, target: DurakCard) =>
  (card.suit === "spades" && card.rank === 12) || (card.suit === target.suit ? card.rank > target.rank
    : card.suit === "diamonds" && target.suit !== "clubs");

/* Места по часовой стрелке от меня: слева снизу вверх, дальше напротив и вниз справа. */
const PLACES: Record<number, string[]> = {
  1: ["top"],
  2: ["left", "right"],
  3: ["left", "top", "right"],
  4: ["left", "tl", "tr", "right"],
  5: ["left", "tl", "top", "tr", "right"],
};

function useSecondsLeft(deadlineAt: number | null) {
  const [now, setNow] = useState(Date.now());
  useEffect(() => {
    const timer = window.setInterval(() => setNow(Date.now()), 500);
    return () => window.clearInterval(timer);
  }, []);
  return deadlineAt === null ? null : Math.max(0, Math.ceil((deadlineAt - now) / 1000));
}

export function Table({ view, online, demo, notice, deadline, onAction, onExit, onLeave, onReconnect, onAgain, canAgain, bubbles, butterflies, onSmiley, vip, transferGame }: {
  view: DurakPlayerView;
  online: boolean;
  demo: boolean;
  notice: string;
  deadline: { playerId: string; deadlineAt: number } | null;
  onAction: (action: Action) => void;
  onExit: () => void;
  onLeave: () => void;
  onReconnect: () => void;
  onAgain: () => void;
  canAgain: boolean;
  bubbles: Record<string, Smiley & { id: number }>;
  butterflies: number | null;
  onSmiley: (smiley: Smiley) => void;
  vip: boolean;
  transferGame: boolean;
}) {
  const [selected, setSelected] = useState<string | null>(null);
  const [asking, setAsking] = useState(false);
  const [picking, setPicking] = useState(false);
  const [muted, setMuted] = useState(() => { try { return localStorage.getItem("durak.muted") === "1"; } catch { return false; } });
  const mute = () => {
    try { localStorage.setItem("durak.muted", muted ? "" : "1"); } catch { /* не запомним — не беда */ }
    setMuted(!muted);
  };
  const me = view.you.id;
  const second = view.secondTrump?.card;
  const trumps: string[] = second ? [view.trumpSuit, second.suit] : [view.trumpSuit];
  const isTrump = (card: DurakCard) => trumps.includes(card.suit);
  // второй козырь открылся — показываем всем несколько секунд
  const [reveal, setReveal] = useState(false);
  const hadSecond = useRef(Boolean(second));
  useEffect(() => {
    if (!second || hadSecond.current) { hadSecond.current = Boolean(second); return; }
    hadSecond.current = true;
    setReveal(true);
    const timer = window.setTimeout(() => setReveal(false), 3500);
    return () => window.clearTimeout(timer);
  }, [second?.id]);
  const [words, setWords] = useState("");
  // следующая партия начинается сама через 5 секунд; кто не хочет — «В лобби»
  const autoNext = !demo && online && view.phase === "finished" && canAgain;
  const [countdown, setCountdown] = useState(5);
  const again = useRef(onAgain);
  again.current = onAgain;
  useEffect(() => {
    setCountdown(5);
    if (!autoNext) return;
    const tick = window.setInterval(() => setCountdown((left) => Math.max(0, left - 1)), 1000);
    const start = window.setTimeout(() => again.current(), 5000);
    return () => { window.clearInterval(tick); window.clearTimeout(start); };
  }, [autoNext]);
  const seat = view.players.findIndex((player) => player.id === me);
  // соперники по кругу, начиная со следующего за мной
  const others = view.players.slice(seat + 1).concat(view.players.slice(0, seat));
  const playing = view.phase === "attack" || view.phase === "defense";
  const attacking = view.attackerId === me;
  const defending = view.defenderId === me;
  const open = view.table.findIndex((pair) => !pair.defense);
  const chosen = view.you.hand.some((card) => card.id === selected) ? selected : null;
  const chinese = view.chinese;
  // в быстрой игре можно выбрать несколько карт подряд
  const [picked, setPicked] = useState<string[]>([]);
  const hand = [...view.you.hand].sort((a, b) =>
    Number(isTrump(a)) - Number(isTrump(b)) || a.suit.localeCompare(b.suit) || a.rank - b.rank);
  const seconds = useSecondsLeft(playing && deadline ? deadline.deadlineAt : null);
  const [quiet, setQuiet] = useState(() => { try { return localStorage.getItem("durak.quiet") === "1"; } catch { return false; } });
  const toggleSound = () => {
    try { localStorage.setItem("durak.quiet", quiet ? "" : "1"); } catch { /* не запомним — не беда */ }
    setQuiet(!quiet);
  };
  useEffect(unlockSound, []);
  const myClock = !demo && online && !view.closing && deadline?.playerId === me;
  useEffect(() => {
    if (!quiet && myClock && seconds !== null && seconds > 0 && seconds <= 5) warnTurnEnd(seconds);
  }, [seconds, myClock]);
  const nameOf = (id: string) => {
    const index = view.players.findIndex((player) => player.id === id);
    return view.players[index]?.name ?? `Игрок ${index + 1}`;
  };
  // в середине фразы «Игрок 2» пишем со строчной, а имя оставляем как есть
  const inSentence = (id: string) => view.players.find((player) => player.id === id)?.name ?? nameOf(id).toLowerCase();
  // свои смайлики видны всегда, чужие можно выключить
  const bubbleOf = (id: string) => {
    const bubble = muted && id !== me ? undefined : bubbles[id];
    return bubble ? <span key={bubble.id} className="bubble" role="status"><SmileyFace smiley={bubble} /></span> : null;
  };
  const pick = (smiley: Smiley) => { setPicking(false); onSmiley(smiley); };
  const smileyButton = !demo && <button type="button" className="btn small smile" disabled={!online}
    aria-label="Смайлики" aria-expanded={picking} onClick={() => setPicking(!picking)}>😀</button>;

  const send = (action: Action) => { setSelected(null); setPicked([]); onAction(action); };
  const myTurn = Boolean(chinese) && !demo && online && view.phase === "attack" && attacking;
  const chosenCards = view.you.hand.filter((card) => picked.includes(card.id)).sort((a, b) => a.rank - b.rank);
  const pile = chinese?.pile ?? [];
  const topCard = pile[pile.length - 1];
  const together = (cards: DurakCard[]) => cards.length === 1 || (cards.length > 1 && Boolean(chinese?.fast)
    && cards.every((card, i) => i === 0 || (card.suit === cards[0]!.suit && card.rank === cards[i - 1]!.rank + 1)));
  const canPut = (cards: DurakCard[]) => myTurn && together(cards) && (!topCard || chineseBeats(cards[0]!, topCard));
  const low = pile[0];
  const highest = chosenCards[chosenCards.length - 1];
  const canSlip = myTurn && Boolean(chinese?.fast) && together(chosenCards) && low !== undefined && highest !== undefined
    && highest.suit === low.suit && highest.rank === low.rank - 1;
  const put = (cards: DurakCard[]) => { if (canPut(cards)) send({ type: "play", cardIds: cards.map((card) => card.id) }); };
  const myPacks = chinese?.packs[me];
  const openBlind = myTurn && view.you.hand.length === 0 && (myPacks?.count ?? 0) > 0;
  // пачка ушла в биту — показываем это коротко всем
  const [burnt, setBurnt] = useState(false);
  const discarded = useRef(view.discardCount);
  useEffect(() => {
    const grew = view.discardCount > discarded.current;
    discarded.current = view.discardCount;
    if (!chinese || !grew) return;
    setBurnt(true);
    const timer = window.setTimeout(() => setBurnt(false), 1600);
    return () => window.clearTimeout(timer);
  }, [view.discardCount]);
  const myMove = !demo && online && (
    (view.phase === "attack" && attacking) ||
    (view.phase === "defense" && (view.closing ? !defending && !(view.closing === "bito" && attacking) : !defending || open >= 0)));
  const canPlay = myMove && chosen !== null;
  const play = (cardId = chosen, pairIndex?: number) => {
    const card = view.you.hand.find((entry) => entry.id === cardId);
    if (!card || !myMove) return;
    if (view.phase === "attack") send({ type: "attack", cardId: card.id });
    else if (!defending) send({ type: "throw-in", cardId: card.id });
    else {
      // без указанной цели бьём первую карту, которую эта карта берёт
      const fits = view.table.findIndex((pair) => !pair.defense && beats(pair.attack, card, trumps));
      send({ type: "defend", pairIndex: pairIndex ?? (fits >= 0 ? fits : open), cardId: card.id });
    }
  };

  // Двойное нажатие и перетаскивание на стол; pointer-события работают и мышью, и пальцем.
  const lastTap = useRef({ id: "", at: 0 });
  const press = useRef<{ id: string; x: number; y: number; moved: boolean } | null>(null);
  const swallowClick = useRef(false);
  const [drag, setDrag] = useState<{ card: DurakCard; x: number; y: number } | null>(null);
  const tap = (id: string, now: number) => {
    if (swallowClick.current) { swallowClick.current = false; return; }
    const double = lastTap.current.id === id && now - lastTap.current.at < 500;
    lastTap.current = { id: double ? "" : id, at: now };
    if (chinese) {
      const card = view.you.hand.find((entry) => entry.id === id)!;
      if (double) { setPicked([id]); put([card]); }
      else setPicked(picked.includes(id) ? picked.filter((entry) => entry !== id) : chinese.fast ? [...picked, id] : [id]);
      return;
    }
    if (double) { setSelected(id); play(id); }
    else setSelected(chosen === id ? null : id);
  };
  const dragHandlers = (card: DurakCard) => ({
    onPointerDown: (event: React.PointerEvent) => {
      swallowClick.current = false;
      if (event.button === 0) press.current = { id: card.id, x: event.clientX, y: event.clientY, moved: false };
    },
    onPointerMove: (event: React.PointerEvent) => {
      const start = press.current;
      if (!start || start.id !== card.id) return;
      if (!start.moved) {
        if (Math.hypot(event.clientX - start.x, event.clientY - start.y) < 12) return;
        start.moved = true;
        event.currentTarget.setPointerCapture(event.pointerId);
        if (!chinese) setSelected(card.id);
        else if (!picked.includes(card.id)) setPicked([card.id]);
      }
      setDrag({ card, x: event.clientX, y: event.clientY });
    },
    onPointerUp: (event: React.PointerEvent) => {
      const start = press.current;
      press.current = null;
      setDrag(null);
      if (!start?.moved) return;
      swallowClick.current = true;
      const under = document.elementFromPoint(event.clientX, event.clientY);
      if (!under?.closest(".felt")) return;
      if (chinese) { put(picked.includes(card.id) ? chosenCards : [card]); return; }
      const index = under.closest<HTMLElement>("[data-pair]")?.dataset.pair;
      const pair = index === undefined ? undefined : view.table[Number(index)];
      play(card.id, pair && !pair.defense ? Number(index) : undefined);
    },
    onPointerCancel: () => { press.current = null; setDrag(null); },
  });
  // перевод: пока ничего не отбито, картой того же достоинства и если следующему хватает карт
  const nextPlayer = others.find((player) => view.drawPileCount > 0 || player.handCount > 0);
  const chosenCard = view.you.hand.find((card) => card.id === chosen);
  const canTransfer = transferGame && myMove && defending && view.phase === "defense" && chosenCard !== undefined
    && view.table.length > 0 && view.table.every((pair) => !pair.defense)
    && view.table.some((pair) => pair.attack.rank === chosenCard.rank)
    && nextPlayer !== undefined && view.table.length + 1 <= Math.min(6, nextPlayer.handCount);
  const playLabel = view.phase === "attack" ? "Ходить" : defending ? "Побить" : "Подкинуть";

  const status = view.phase === "finished" ? "Партия окончена"
    : chinese ? (!attacking ? `Ходит ${inSentence(view.attackerId)}`
      : openBlind ? "Откройте закрытую карту" : pile.length ? "Бейте или берите нижнюю" : "Ваш ход")
    : view.closing === "take" ? (defending ? "Берёте — вам могут подкинуть" : `${nameOf(view.defenderId)} берёт — успейте подкинуть`)
    : view.closing === "bito" ? (attacking || defending ? "Бито — ждём остальных" : "Бито — успейте подкинуть")
    : view.phase === "attack" ? (attacking ? "Ваш ход" : `Ходит ${inSentence(view.attackerId)}`)
    : open < 0 && view.table.length > 0 ? (attacking ? "Всё побито — подкиньте или «Бито»" : "Всё побито")
    : defending ? "Отбивайтесь"
    : `Отбивается ${inSentence(view.defenderId)} — можно подкинуть`;

  return <main className="page table-page">
    <header className="topbar">
      <Brand onClick={() => demo || view.phase === "finished" ? onExit() : setAsking(true)} />
      <span className={`chip ${online ? "live" : "off"}`}>{demo ? "Пример стола" : online ? "В сети" : "Нет связи"}</span>
      {!demo && <button type="button" className="btn small sound" aria-pressed={!quiet} aria-label="Звук конца хода"
        title={quiet ? "Звук выключен" : "Звук включён"} onClick={toggleSound}>
        <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 9h4l5-4v14l-5-4H4z" fill="currentColor" />
          <path d={quiet ? "M16 9l6 6m0-6l-6 6" : "M16 8.5a5 5 0 0 1 0 7M18.5 6a8.5 8.5 0 0 1 0 12"} fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" /></svg>
      </button>}
      <button type="button" className="btn small" onClick={() => demo || view.phase === "finished" ? onExit() : setAsking(true)}>Выйти</button>
    </header>

    <div className="arena">
      {/* на широком экране обёртка «прозрачна», на телефоне это общий ряд соперников */}
      <div className="opponents">
      {others.map((player, index) => <div key={player.id} style={{ gridArea: PLACES[others.length]![index] }}
        className={`seat ${player.id === view.attackerId ? "attacks" : ""} ${!chinese && player.id === view.defenderId ? "defends" : ""} ${player.connected ? "" : "away"}`}>
        <div className="backs">{Array.from({ length: Math.min(player.handCount, 6) }, (_, index) => <CardBack key={index} />)}</div>
        <b><span className="seat-name">{nameOf(player.id)}</span> · {player.handCount}</b>
        {(chinese?.packs[player.id]?.count ?? 0) > 0 && <small className="packs">закрытых троек: {chinese!.packs[player.id]!.count}</small>}
        {bubbleOf(player.id)}
        <small>{!player.connected ? "отключился" : player.id === view.attackerId ? "ходит" : chinese?.out.includes(player.id) ? "вышел из игры" : !chinese && player.id === view.defenderId ? "отбивается" : "ждёт"}</small>
      </div>)}
      </div>

    <section className={`felt ${drag && myMove ? "drop" : ""}`}>
      <img className="felt-butterfly" src="/butterfly.webp" alt="" />
      <div className="deck">
        <div className="deck-cards">
          {view.drawPileCount > (view.trumpCardAvailable ? 1 : 0) && <CardBack className="stack" />}
          {view.trumpCardAvailable
            ? <Card card={view.trumpCard} className="trump" />
            : <span className={`trump-sign ${view.trumpSuit}`} aria-hidden="true">{SUIT_SIGN[view.trumpSuit]}</span>}
        </div>
        {view.secondTrump && !second && <span className="hidden-trump"><CardBack />второй козырь скрыт</span>}
        <span>{view.drawPileCount ? `в колоде ${view.drawPileCount}` : "колода пуста"}</span>
        <span className={`trump-name ${view.trumpSuit}`}>козырь {SUIT_SIGN[view.trumpSuit]} {SUIT_NAME[view.trumpSuit]}</span>
        {second && <span className={`trump-name ${second.suit}`}>и {SUIT_SIGN[second.suit]} {SUIT_NAME[second.suit]}</span>}
        {chinese && <span className="deck-note">♣ бьются только трефами<br />дама ♠ бьёт всё</span>}
      </div>
      {chinese ? <div className="pile" aria-label="Карты на столе">
        {pile.length === 0 && view.phase !== "finished" && <p className="empty">Стол свободен</p>}
        {pile.map((card, index) => <div key={card.id} className={index === pile.length - 1 ? "top" : ""}>
          <Card card={card} />
          {index === 0 && pile.length > 1 && <small>нижняя</small>}
        </div>)}
        {burnt && <b className="burnt" role="status">Бита!</b>}
      </div>
      : <div className="pairs">
        {view.table.length === 0 && view.phase !== "finished" && <p className="empty">Стол свободен</p>}
        {view.table.map((pair, index) => {
          const target = defending && chosen !== null && !pair.defense && !demo;
          return <button type="button" key={pair.attack.id} className={`pair ${target ? "target" : ""}`}
            disabled={!target} onClick={() => play(chosen, index)} data-pair={index}
            aria-label={target ? `Побить карту: ${cardName(pair.attack)}` : cardName(pair.attack)}>
            <Card card={pair.attack} />
            {pair.defense && <Card card={pair.defense} className="cover" />}
          </button>;
        })}
      </div>}
    </section>
    </div>

    <section className="turn">
      {bubbleOf(me)}
      {smileyButton}
      <div>
        <strong>{status}</strong>
        <small>{notice}</small>
      </div>
      {seconds !== null && <span className={`timer ${seconds <= 5 ? "hurry" : ""} ${deadline?.playerId === me ? "mine" : ""}`}>{seconds}</span>}
    </section>

    {myPacks && myPacks.count > 0 && <section className="my-packs" aria-label="Ваши закрытые карты">
      {Array.from({ length: myPacks.next }, (_, index) => <button type="button" key={index} disabled={!openBlind}
        aria-label={`Открыть закрытую карту ${index + 1}`} onClick={() => send({ type: "blind", index })}><CardBack /></button>)}
      <small>{openBlind ? "нажмите на любую" : myPacks.count > 1 ? `троек: ${myPacks.count}` : "закрытая тройка"}</small>
    </section>}

    <section className="hand" style={{ "--count": hand.length } as React.CSSProperties}>
      {hand.map((card) => <button type="button" key={card.id}
        className={`hand-card ${chosen === card.id || picked.includes(card.id) ? "selected" : ""} ${isTrump(card) ? "is-trump" : ""}`}
        aria-label={cardName(card)} aria-pressed={chosen === card.id || picked.includes(card.id)} onClick={(event) => tap(card.id, event.timeStamp)} {...dragHandlers(card)}>
        <Card card={card} />
      </button>)}
    </section>

    <div className="actions">
      {!online && !demo && <button type="button" className="btn primary" onClick={onReconnect}>Переподключиться</button>}
      {defending && view.phase === "defense" && !view.closing &&
        <button type="button" className="btn" disabled={!online || demo} onClick={() => send({ type: "take" })}>Беру</button>}
      {attacking && view.phase === "defense" && !view.closing &&
        <button type="button" className="btn" disabled={!online || demo || open >= 0} onClick={() => send({ type: "finish-attack" })}>Бито</button>}
      {canTransfer && <button type="button" className="btn" onClick={() => send({ type: "transfer", cardId: chosen! })}>Перевести</button>}
      {myTurn && pile.length > 0 && <button type="button" className="btn" onClick={() => send({ type: "take" })}>Взять нижнюю</button>}
      {canSlip && <button type="button" className="btn" onClick={() => send({ type: "under", cardIds: chosenCards.map((card) => card.id) })}>Под низ</button>}
      {chinese && view.phase === "attack" && attacking && <button type="button" className="btn primary" disabled={!canPut(chosenCards)}
        onClick={() => put(chosenCards)}>{pile.length ? "Побить" : "Ходить"}</button>}
      {!chinese && !(view.closing && (defending || (view.closing === "bito" && attacking))) && (view.phase === "defense" || (view.phase === "attack" && attacking)) && <button type="button" className="btn primary" disabled={!canPlay} onClick={() => play()}>{playLabel}</button>}
    </div>

    {reveal && second && <div className="reveal" role="status" onClick={() => setReveal(false)}>
      <b>Второй козырь!</b>
      <Card card={second} />
      <span className={`trump-name ${second.suit}`}>{SUIT_SIGN[second.suit]} {SUIT_NAME[second.suit]}</span>
    </div>}

    {drag && <div className="drag-card" style={{ left: drag.x, top: drag.y }}><Card card={drag.card} /></div>}

    {asking && playing && <div className="overlay" onClick={() => setAsking(false)}>
      <div className="dialog leave" role="dialog" aria-modal="true" aria-label="Выход из партии" onClick={(event) => event.stopPropagation()}>
        <h2>Выйти из партии?</h2>
        <button type="button" className="btn primary wide" onClick={onExit}>Выйти ненадолго — место сохранится</button>
        <button type="button" className="btn wide danger" onClick={onLeave}>Покинуть партию совсем</button>
        <button type="button" className="link" onClick={() => setAsking(false)}>Остаться</button>
      </div>
    </div>}

    {view.phase === "finished" && <div className="overlay">
      <div className="dialog result">
        <img src="/butterfly.webp" alt="" />
        <h2>{view.loserId === me ? "Вы остались в дураках" : view.loserId === null ? "Ничья" : "Победа!"}</h2>
        {!demo && <button type="button" className="btn primary" disabled={!canAgain} onClick={onAgain}>Войти в игру</button>}
        {!demo && !canAgain && <small>Ждём второго игрока за столом</small>}
        {autoNext && <small role="timer">Новая партия тем же составом через {countdown}…</small>}
        {notice && <small>{notice}</small>}
        <div className="result-chat">
          {view.players.filter((player) => bubbleOf(player.id)).map((player) =>
            <div key={player.id}>{bubbleOf(player.id)}<small>{player.id === me ? "Вы" : nameOf(player.id)}</small></div>)}
        </div>
        {smileyButton}
        <button type="button" className="btn" onClick={onExit}>В лобби</button>
      </div>
    </div>}
    {picking && <div className="overlay sheet" onClick={() => setPicking(false)}>
      <div className="dialog picker" role="dialog" aria-modal="true" aria-label="Смайлики" onClick={(event) => event.stopPropagation()}>
        {vip ? <><p>GlikaVIP: всё бесплатно</p>
          <form className="say" onSubmit={(event) => {
            event.preventDefault();
            const text = words.trim();
            if (text) { pick({ kind: "text", value: text }); setWords(""); }
          }}>
            <input className="nick" aria-label="Сообщение из одного-двух слов" placeholder="Одно-два слова" maxLength={24} value={words}
              onChange={(event) => setWords(event.target.value.replace(/^\s+/, "").split(/\s+/).slice(0, 2).join(" "))} />
            <button type="submit" className="btn small" disabled={!words.trim()}>Сказать</button>
          </form></>
        : <p>Смайлик стоит <Coins count={SMILEY_PRICE} />{butterflies !== null && <> · у вас <Coins count={butterflies} /></>}</p>}
        <div className="stickers">{Object.entries(STICKERS).map(([value, label]) =>
          <button type="button" key={value} disabled={!vip && butterflies !== null && butterflies < SMILEY_PRICE}
            onClick={() => pick({ kind: "sticker", value })}><img src={`/stickers/${value}.svg`} alt="" /><small>{label}</small></button>)}</div>
        <div className="emojis">{EMOJI.map((value) =>
          <button type="button" key={value} disabled={!vip && butterflies !== null && butterflies < SMILEY_PRICE}
            onClick={() => pick({ kind: "emoji", value })}>{value}</button>)}</div>
        <button type="button" className="link" onClick={mute}>{muted ? "Показывать чужие смайлики" : "Не показывать чужие смайлики"}</button>
        <button type="button" className="link" onClick={() => setPicking(false)}>Закрыть</button>
      </div>
    </div>}
  </main>;
}
