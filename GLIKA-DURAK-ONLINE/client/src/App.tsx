import { useEffect, useMemo, useRef, useState } from "react";
import { createGuestSession, createLobbyRoom, enterLobbyRoom, joinLobbyRoom, quickJoinLobbyRoom, listLobbyRooms, DurakConnection, type DurakPlayerView, type DurakSuit, type GuestSession, type LobbyRoom } from "./durak-client";

type Suit = "♠" | "♥" | "♦" | "♣";
type Card = { id: string; rank: string; suit: Suit; red: boolean };
type Mode = "throw-in" | "transfer";
const suitGlyph: Record<DurakSuit, Suit> = { spades: "♠", hearts: "♥", diamonds: "♦", clubs: "♣" };
const rankLabel = (rank: number) => ({ 11: "В", 12: "Д", 13: "К", 14: "Т" }[rank] ?? String(rank));

const makeCard = (rank: string, suit: Suit, id: string): Card => ({
  id, rank, suit, red: suit === "♥" || suit === "♦",
});

const startingHand: Card[] = [
  makeCard("6", "♠", "c1"), makeCard("8", "♥", "c2"),
  makeCard("10", "♣", "c3"), makeCard("В", "♦", "c4"),
  makeCard("К", "♠", "c5"), makeCard("Т", "♥", "c6"),
];

function Butterfly() {
  return <svg className="butterfly" viewBox="0 0 64 54" aria-hidden="true">
    <path d="M30 24C20 2 3 2 5 19c1 9 10 13 22 12C13 30 8 40 16 47c7 6 14-2 16-14 2 12 9 20 16 14 8-7 3-17-11-16 12 1 21-3 22-12C61 2 44 2 34 24l-2 8-2-8Z" />
    <path d="M29 15 24 4M35 15l5-11" className="antenna" />
  </svg>;
}

function PlayingCard({ card, selected, onClick, small = false }: {
  card: Card; selected?: boolean; onClick?: () => void; small?: boolean;
}) {
  return <button type="button" className={`playing-card ${card.red ? "red" : ""} ${selected ? "selected" : ""} ${small ? "small" : ""}`} onClick={onClick} aria-pressed={selected}>
    <span className="card-corner">{card.rank}<br />{card.suit}</span>
    <span className="card-center">{card.suit}</span>
    <span className="card-corner bottom">{card.rank}<br />{card.suit}</span>
  </button>;
}

export default function App() {
  const [screen, setScreen] = useState<"home" | "table">("home");
  const [mode, setMode] = useState<Mode>("throw-in");
  const [selected, setSelected] = useState<string | null>(null);
  const [hand, setHand] = useState(startingHand);
  const [message, setMessage] = useState("Ваш ход — начните атаку");
  const [tableCards, setTableCards] = useState<Card[]>([]);
  const [roomCode, setRoomCode] = useState("");
  const [roomId, setRoomId] = useState((import.meta as ImportMeta & { env?: Record<string, string> }).env?.VITE_DURAK_ROOM_ID ?? "");
  const [autoJoinRoomId, setAutoJoinRoomId] = useState<string | null>(null);
  const defaultWsUrl = `${window.location.protocol === "https:" ? "wss:" : "ws:"}//${window.location.host}/ws`;
  const [wsUrl, setWsUrl] = useState((import.meta as ImportMeta & { env?: Record<string, string> }).env?.VITE_DURAK_WS_URL || defaultWsUrl);
  const apiUrl = (import.meta as ImportMeta & { env?: Record<string, string> }).env?.VITE_DURAK_API_URL ?? window.location.origin;
  const [guest, setGuest] = useState<GuestSession | null>(null);
  const [lobbyRooms, setLobbyRooms] = useState<LobbyRoom[]>([]);
  const [capacity, setCapacity] = useState(2);
  const [joinCodeInput, setJoinCodeInput] = useState("");
  const [lobbyBusy, setLobbyBusy] = useState(false);
  const [connectionStatus, setConnectionStatus] = useState<"disconnected" | "connecting" | "connected" | "error">("disconnected");
  const [serverView, setServerView] = useState<DurakPlayerView | null>(null);
  const connectionRef = useRef<DurakConnection | null>(null);
  useEffect(() => {
    let cancelled = false;
    createGuestSession(apiUrl).then((session) => { if (!cancelled) setGuest(session); })
      .catch(() => { if (!cancelled) setMessage("Гостевая авторизация недоступна. Проверьте адрес сервера и разрешённый Origin."); });
    return () => { cancelled = true; connectionRef.current?.disconnect(); };
  }, [apiUrl]);
  const quickJoin = async () => {
    if (!guest) { setMessage("Гостевая авторизация ещё не готова."); return; }
    setLobbyBusy(true);
    try {
      const room = await quickJoinLobbyRoom(apiUrl, guest.token);
      setRoomId(room.roomId);
      setAutoJoinRoomId(room.status === "active" || room.playerCount >= room.capacity ? null : room.roomId);
      setRoomCode("");
      if (room.status === "active" || room.playerCount === room.capacity) {
        setMessage("Нашли стол. Подключаем партию…");
        connectToRoomWithToken(room.roomId);
      } else {
        setMessage(`Нашли открытый стол ${room.joinCode}. Ожидаем игроков (${room.playerCount}/${room.capacity}).`);
        await listLobbyRooms(apiUrl, guest.token).then(setLobbyRooms);
      }
    } catch (error) {
      setMessage(error instanceof Error && error.message === "NO_OPEN_TABLES"
        ? "Свободных столов пока нет. Создайте новый или попробуйте позже."
        : error instanceof Error ? error.message : "Быстрый поиск не удался.");
    } finally { setLobbyBusy(false); }
  };
  const refreshLobby = async () => {
    if (!guest) { setMessage("Подключаем гостевую сессию…"); return; }
    setLobbyBusy(true);
    try { setLobbyRooms(await listLobbyRooms(apiUrl, guest.token)); setMessage("Список открытых столов обновлён."); }
    catch (error) { setMessage(error instanceof Error ? error.message : "Не удалось загрузить столы."); }
    finally { setLobbyBusy(false); }
  };
  useEffect(() => {
    if (!guest || screen !== "home") return;
    let running = false;
    const poll = () => {
      if (running) return;
      running = true;
      listLobbyRooms(apiUrl, guest.token)
        .then(setLobbyRooms)
        .catch(() => undefined)
        .finally(() => { running = false; });
    };
    poll();
    const timer = window.setInterval(poll, 8000);
    return () => window.clearInterval(timer);
  }, [guest, apiUrl, screen]);
  const createPublicTable = async () => {
    if (!guest) { setMessage("Гостевая авторизация ещё не готова."); return; }
    setLobbyBusy(true);
    try {
      const room = await createLobbyRoom(apiUrl, guest.token, capacity);
      setRoomId(room.roomId);
      setAutoJoinRoomId(room.roomId);
      setRoomCode("");
      setMessage(`Стол создан. Код для друзей: ${room.joinCode}. Ожидаем игроков (${room.playerCount}/${room.capacity}).`);
      await refreshLobby();
    } catch (error) { setMessage(error instanceof Error ? error.message : "Не удалось создать стол."); }
    finally { setLobbyBusy(false); }
  };
  const enterPublicTable = async (code: string) => {
    if (!guest) { setMessage("Гостевая авторизация ещё не готова."); return; }
    setLobbyBusy(true);
    try {
      const room = await joinLobbyRoom(apiUrl, guest.token, code);
      setRoomId(room.roomId);
      setAutoJoinRoomId(room.playerCount < room.capacity ? room.roomId : null);
      setRoomCode("");
      if (room.playerCount < room.capacity) {
        setMessage(`Вы за столом ${room.joinCode}: ожидаем остальных игроков (${room.playerCount}/${room.capacity}).`);
      } else {
        setMessage("Все места заняты. Подключаем партию…");
        connectToRoomWithToken(room.roomId);
      }
      await refreshLobby();
    } catch (error) { setMessage(error instanceof Error ? error.message : "Не удалось войти за стол."); }
    finally { setLobbyBusy(false); }
  };
  const enterMyTable = async () => {
    if (!guest || !roomId) { setMessage("Сначала создайте стол."); return; }
    setLobbyBusy(true);
    try {
      await enterLobbyRoom(apiUrl, guest.token, roomId);
      connectToRoomWithToken(roomId);
    } catch (error) { setMessage(error instanceof Error ? error.message : "Партия ещё не началась."); }
    finally { setLobbyBusy(false); }
  };
  const connectToRoomWithToken = (targetRoomId: string) => {
    if (!wsUrl.trim() || !guest) { setMessage("Укажите WebSocket URL и дождитесь гостевой авторизации."); return; }
    connectionRef.current?.disconnect();
    const connection = new DurakConnection(wsUrl.trim(), (incoming) => {
      if ("view" in incoming) { setServerView(incoming.view); setScreen("table"); setMessage("Вы подключены к реальной онлайн-партии."); }
      else if (incoming.type === "error") setMessage("Ошибка сервера: " + incoming.code);
    }, setConnectionStatus, guest.token);
    connectionRef.current = connection;
    connection.connect(targetRoomId);
  };
  const autoConnectedRoomRef = useRef<string | null>(null);
  useEffect(() => {
    if (!guest || !autoJoinRoomId || screen !== "home") return;
    let cancelled = false;
    let checking = false;
    const checkRoom = async () => {
      if (checking || autoConnectedRoomRef.current === autoJoinRoomId) return;
      checking = true;
      try {
        await enterLobbyRoom(apiUrl, guest.token, autoJoinRoomId);
        if (cancelled || autoConnectedRoomRef.current === autoJoinRoomId) return;
        autoConnectedRoomRef.current = autoJoinRoomId;
        setMessage("Все места заняты. Подключаем вас к начавшейся партии…");
        connectToRoomWithToken(autoJoinRoomId);
      } catch {
        // A waiting room returns 403 until the server has activated the table.
      } finally {
        checking = false;
      }
    };
    void checkRoom();
    const timer = window.setInterval(() => { void checkRoom(); }, 4000);
    return () => { cancelled = true; window.clearInterval(timer); };
  }, [guest, autoJoinRoomId, screen, apiUrl]);
  useEffect(() => () => connectionRef.current?.disconnect(), []);
  const connectToRoom = () => {
    if (!wsUrl.trim() || !roomId.trim()) { setMessage("Укажите WebSocket URL сервера и ID комнаты."); setConnectionStatus("error"); return; }
    connectionRef.current?.disconnect();
    if (!guest) { setMessage("Гостевая авторизация ещё не готова."); return; }
    const connection = new DurakConnection(wsUrl.trim(), (incoming) => {
      if ("view" in incoming) { setServerView(incoming.view); setScreen("table"); setMessage("Состояние партии получено с сервера."); }
      else if (incoming.type === "error") setMessage("Ошибка сервера: " + incoming.code);
    }, setConnectionStatus, guest.token);
    connectionRef.current = connection;
    connection.connect(roomId.trim(), roomCode || undefined);
  };
  const serverCard = (card: { id: string; rank: number; suit: DurakSuit }): Card => makeCard(rankLabel(card.rank), suitGlyph[card.suit], card.id);
  const trump = useMemo(() => makeCard("7", "♦", "trump"), []);

  const playCard = () => {
    if (serverView) {
      if (!selected || !connectionRef.current) { setMessage("Выберите карту."); return; }
      if (serverView.phase === "attack") {
        if (serverView.attackerId !== serverView.you.id) { setMessage("Сейчас ход соперника."); return; }
        connectionRef.current.action({ type: "attack", cardId: selected });
      } else if (serverView.phase === "defense" && serverView.defenderId === serverView.you.id) {
        const pairIndex = serverView.table.findIndex((pair) => !pair.defense);
        if (pairIndex < 0) { setMessage("Нет атакующей карты для защиты."); return; }
        connectionRef.current.action({ type: "defend", pairIndex, cardId: selected });
      } else if (serverView.phase === "defense" && serverView.defenderId !== serverView.you.id) {
        connectionRef.current.action({ type: "throw-in", cardId: selected });
      } else {
        setMessage("Сейчас нельзя сыграть эту карту.");
        return;
      }
      setSelected(null); return;
    }
    const card = hand.find((entry) => entry.id === selected);
    if (!card) {
      setMessage("Сначала выберите карту в руке");
      return;
    }
    setTableCards((current) => [...current, card]);
    setHand((current) => current.filter((entry) => entry.id !== card.id));
    setSelected(null);
    setMessage(`Вы положили ${card.rank}${card.suit}. Деморежим: ход записан локально.`);
  };

  const takeCards = () => {
    if (serverView) { connectionRef.current?.action({ type: "take" }); return; }
    setHand((current) => [...current, ...tableCards]);
    setTableCards([]);
    setMessage("Вы взяли карты со стола. Это демонстрационное действие.");
  };

  const displayedHand = serverView ? serverView.you.hand.map(serverCard) : hand;
  const displayedTrump = serverView ? serverCard(serverView.trumpCard) : trump;
  const isDefender = Boolean(serverView && serverView.phase === "defense" && serverView.defenderId === serverView.you.id);
  const allCardsDefended = Boolean(serverView && serverView.table.length > 0 && serverView.table.every((pair) => pair.defense));
  const phaseLabel = !serverView ? "ДЕМО" : serverView.phase === "attack" ? "АТАКА" : serverView.phase === "defense" ? "ЗАЩИТА" : serverView.phase === "round-resolution" ? "ЗАВЕРШЕНИЕ РАУНДА" : "ПАРТИЯ ЗАВЕРШЕНА";
  const turnLabel = !serverView ? message : serverView.phase === "finished" ? "Партия завершена" : serverView.phase === "attack" ? (serverView.attackerId === serverView.you.id ? "Ваш ход — начните атаку" : "Ожидаем атаку соперника") : isDefender ? "Ваш ход — отбить или взять" : "Ожидаем действий игроков";
  if (screen === "table") {
    return <main className="app-shell game-shell">
      <header className="topbar">
        <button className="brand compact" onClick={() => setScreen("home")}><Butterfly /><span>GLIKA <b>DURAK</b></span></button>
        <div className="room-pill"><span className="live-dot" /> {serverView ? "ОНЛАЙН-КОМНАТА" : "ДЕМО-СТОЛ"} <span className="divider-dot">·</span> {serverView ? connectionStatus.toUpperCase() : mode === "throw-in" ? "ПОДКИДНОЙ" : "ПЕРЕВОДНОЙ"}</div>
        <button className="ghost-button" onClick={() => setScreen("home")}>Выйти</button>
      </header>
      <section className="game-info">
        <div><span className="eyebrow">ИГРОВОЙ СТОЛ · {phaseLabel}</span><h1>Партия <em>{serverView ? "онлайн" : "демо"}</em></h1></div>
        <div className="turn-clock"><span>СОЕДИНЕНИЕ</span><strong>{serverView ? connectionStatus.toUpperCase() : "DEMO"}</strong></div>
      </section>
      <section className="table-felt">
        <div className="opponents">
          {serverView ? serverView.players.filter((player) => player.id !== serverView.you.id).map((player, index) => <div className="player-chip" key={player.id}><div className="avatar">{String.fromCharCode(65 + index)}</div><div><b>{player.id.slice(0, 12)}</b><small>{player.handCount} карт · {player.id === serverView.attackerId ? "атакует" : player.id === serverView.defenderId ? "защищается" : "за столом"}</small></div><span className="status-dot" style={{ opacity: player.connected ? 1 : .25 }} /></div>) : <div className="player-chip"><div className="avatar">A</div><div><b>Демо-соперник</b><small>Локальный режим</small></div></div>}
        </div>
        <div className="center-table">
          <div className="deck-stack"><div className="deck-card"><Butterfly /></div><span>{serverView ? serverView.drawPileCount : 24}</span></div>
          <div className="trump-area"><span className="table-label">КОЗЫРЬ</span>{serverView && !serverView.trumpCardAvailable ? <div className="empty-table">Козырь взят</div> : <PlayingCard card={displayedTrump} small />}</div>
          <div className="discard-area"><span className="table-label">АТАКА / ОТБОЙ</span><div className="table-cards">
            {serverView ? (serverView.table.length ? serverView.table.map((pair) => <div key={pair.attack.id} style={{ display: "flex", gap: 4, alignItems: "center" }}><PlayingCard card={serverCard(pair.attack)} small />{pair.defense ? <PlayingCard card={serverCard(pair.defense)} small /> : <span className="table-label">?</span>}</div>) : <div className="empty-table">Стол свободен<br/>ожидаем атаку</div>) : (tableCards.length ? tableCards.map((card) => <PlayingCard key={card.id} card={card} small />) : <div className="empty-table">Демо-стол<br/>без сервера</div>)}
          </div></div>
        </div>
        <div className="opponents bottom-opponent">{serverView && <div className="player-chip"><div className="avatar">Я</div><div><b>Вы</b><small>{serverView.you.hand.length} карт · {serverView.you.id === serverView.attackerId ? "атакующий" : serverView.you.id === serverView.defenderId ? "защитник" : "игрок"}</small></div><span className="status-dot" /></div>}</div>
      </section>
      <div className="action-status"><span className="live-dot" />{turnLabel}</div>
      {serverView?.phase === "finished" && <div className="action-status">{serverView.loserId === serverView.you.id ? "Вы проиграли эту партию." : serverView.winnerIds.includes(serverView.you.id) ? "Поздравляем! Вы победили." : "Партия завершена."}</div>}
      <section className="hand-section">
        <div className="hand-heading"><div><span className="eyebrow">ВАША РУКА</span><h2>{displayedHand.length} <span>карт</span></h2></div><span className="hint">Нажмите на карту, чтобы выбрать</span></div>
        <div className="hand-cards">{displayedHand.map((card) => <PlayingCard key={card.id} card={card} selected={selected === card.id} onClick={() => setSelected(selected === card.id ? null : card.id)} />)}</div>
        <div className="game-actions">
          <button className="action-secondary" disabled={!serverView || !isDefender || serverView.phase !== "defense"} onClick={takeCards}>Взять карты</button>
          <button className="action-secondary" disabled={!serverView || !isDefender || !allCardsDefended} onClick={() => connectionRef.current?.action({ type: "finish-attack" })}>Отбой</button>
          <button className="action-primary" disabled={!selected || !serverView || serverView.phase === "finished" || serverView.phase === "round-resolution" || (serverView.phase === "attack" && serverView.attackerId !== serverView.you.id) || (serverView.phase === "defense" && serverView.defenderId === serverView.you.id && !serverView.table.some((pair) => !pair.defense))} onClick={playCard}>Положить карту <span>→</span></button>
        </div>
      </section>
      <footer className="game-footer"><span>GLIKA MATRIX TABLE</span><span>{serverView ? "СОСТОЯНИЕ ПАРТИИ С СЕРВЕРА" : "ДЕМО-РЕЖИМ · СЕТЕВОЕ ПОДКЛЮЧЕНИЕ ПРИ НАСТРОЕННОМ СЕРВЕРЕ"}</span></footer>
    </main>;
  }

  return <main className="app-shell home-shell">
    <header className="topbar">
      <div className="brand"><Butterfly /><span>GLIKA <b>DURAK</b></span></div>
      <div className="topbar-right"><span className="online-indicator"><i /> ONLINE</span><span className="version">BETA 0.1</span></div>
    </header>
    <section className="hero">
      <div className="hero-copy">
        <span className="eyebrow"><span className="live-dot" /> КАРТОЧНАЯ ИГРА GLIKA</span>
        <h1>ТВОЙ ХОД.<br /><em>ТВОИ ПРАВИЛА.</em></h1>
        <p>Классический дурак в новой цифровой вселенной. Собирай друзей, занимай место за столом и играй.</p>
        <div className="hero-actions"><button className="action-primary large" disabled={!guest || lobbyBusy} onClick={quickJoin}>Играть онлайн <span>→</span></button><button className="action-secondary large" onClick={() => setMessage("Онлайн-комнаты подключим на следующем этапе.")}>Как играть</button></div>
        <div className="hero-stats"><div><strong>36</strong><span>КАРТ В КОЛОДЕ</span></div><div><strong>2–6</strong><span>ИГРОКОВ</span></div><div><strong>0 ₽</strong><span>БЕЗ ПЛАТЫ ЗА ИГРУ</span></div></div>
      </div>
      <div className="hero-art" aria-label="Карты на игровом столе">
        <div className="orbit orbit-one" /><div className="orbit orbit-two" />
        <div className="glow-core"><Butterfly /></div>
        <div className="floating-card card-one"><span>Т</span><b>♠</b></div>
        <div className="floating-card card-two red"><span>Д</span><b>♥</b></div>
        <div className="floating-card card-three"><span>К</span><b>♣</b></div>
        <div className="art-caption">36 КАРТ <i /> ОДНА ПОБЕДА</div>
      </div>
    </section>
    <section className="lobby">
      <div className="section-title"><div><span className="eyebrow">ВЫБЕРИ СВОЮ ИГРУ</span><h2>Игровая зона</h2></div><span className="beta-tag">ПЕРВЫЙ ЭТАП</span></div>
      <div className="lobby-grid">        <article className="lobby-card featured">
          <div className="card-icon">✦</div><span className="eyebrow">ОТКРЫТОЕ ЛОББИ</span><h3>Играть онлайн</h3>
          <p>{guest ? `Гостевой вход активен · ${guest.userId.slice(0, 14)}` : "Получаем бесплатную гостевую сессию…"}</p>
          <label className="eyebrow" htmlFor="durak-capacity">МЕСТ ЗА СТОЛОМ</label>
          <select id="durak-capacity" className="code-input" value={capacity} onChange={(event) => setCapacity(Number(event.target.value))}>
            {[2,3,4,5,6].map((count) => <option key={count} value={count}>{count} игрока</option>)}
          </select>
          <button className="action-primary" disabled={!guest || lobbyBusy} onClick={quickJoin}>Быстрая игра ↗</button>\n          <button className="text-button" disabled={!guest || lobbyBusy} onClick={createPublicTable}>Создать бесплатный стол ↗</button>
          <input className="code-input" value={joinCodeInput} onChange={(event) => setJoinCodeInput(event.target.value.toUpperCase().slice(0,6))} placeholder="КОД СТОЛА" aria-label="Код стола" />
          <button className="text-button" disabled={!guest || lobbyBusy || joinCodeInput.length !== 6} onClick={() => enterPublicTable(joinCodeInput)}>Войти по коду ↗</button>
          <button className="text-button" disabled={!guest || lobbyBusy} onClick={refreshLobby}>{lobbyBusy ? "Загрузка…" : "Обновить открытые столы"}</button>\n          <small className="eyebrow">Список обновляется автоматически каждые 8 секунд</small>
          <button className="text-button" disabled={!guest || lobbyBusy || !roomId} onClick={enterMyTable}>Войти за мой стол ↗</button>
          {lobbyRooms.map((room) => <button key={room.roomId} className="text-button" onClick={() => enterPublicTable(room.joinCode)}>
            Стол {room.joinCode} · {room.playerCount}/{room.capacity} · Войти
          </button>)}
        </article>

        <article className="lobby-card featured">
          <div className="card-icon">✦</div><span className="eyebrow">БЫСТРЫЙ СТАРТ</span><h3>Демо-партия</h3><p>Познакомься с игровым столом и действиями. Без подключения к серверу.</p>
          <button className="text-button" onClick={() => setScreen("table")}>Открыть стол <span>↗</span></button>
        </article>
        <article className="lobby-card">
          <div className="card-icon">⌘</div><span className="eyebrow">СОЗДАТЬ СТОЛ</span><h3>Новая комната</h3><p>Выбери правила и подготовь стол для друзей.</p>
          <div className="mode-switch"><button className={mode === "throw-in" ? "active" : ""} onClick={() => setMode("throw-in")}>Подкидной</button><button className={mode === "transfer" ? "active" : ""} onClick={() => setMode("transfer")}>Переводной</button></div>
          <button className="text-button" onClick={() => setScreen("table")}>Создать демо-стол <span>↗</span></button>
        </article>
        <article className="lobby-card">
          <div className="card-icon">#</div><span className="eyebrow">ПРИСОЕДИНИТЬСЯ</span><h3>Войти по коду</h3><p>Введи код приватной комнаты, чтобы присоединиться к друзьям.</p>
          <p className="connection-hint">Сервер: {new URL(wsUrl).host}</p>
          <input className="code-input" value={roomId} onChange={(event) => setRoomId(event.target.value)} placeholder="ID КОМНАТЫ" aria-label="ID комнаты" />
          <input className="code-input" value={roomCode} onChange={(event) => setRoomCode(event.target.value.replace(/\D/g, "").slice(0, 8))} placeholder="КОД ДОСТУПА (ЕСЛИ НУЖЕН)" inputMode="numeric" aria-label="Код доступа" />
          <button className="text-button" onClick={connectToRoom}>Подключиться · {connectionStatus} <span>↗</span></button>
        </article>
      </div>
    </section>
    <footer className="home-footer"><span><Butterfly /> GLIKA MATRIX</span><span>ИГРАЙ ЧЕСТНО. ИГРАЙ ВМЕСТЕ.</span></footer>
  </main>;
}