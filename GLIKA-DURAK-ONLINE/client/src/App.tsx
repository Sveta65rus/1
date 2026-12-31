import { useEffect, useRef, useState } from "react";
import { createGuestSession, createLobbyRoom, enterLobbyRoom, joinLobbyRoom, quickJoinLobbyRoom, listLobbyRooms, DurakConnection, type DurakPlayerView, type GuestSession, type LobbyRoom } from "./durak-client";
import { Table, type Action } from "./Table";
import { Brand, Card, MatrixRain, Rules } from "./ui";

const ERRORS: Record<string, string> = {
  NO_OPEN_TABLES: "Свободных столов пока нет — создайте свой.",
  RATE_LIMITED: "Слишком часто. Подождите минуту.",
  ROOM_NOT_FOUND_OR_FULL: "Этот стол уже занят или закрыт.",
  ROOM_NOT_ACTIVE_OR_NOT_MEMBER: "Партия ещё не началась.",
  ROOM_NOT_FOUND: "Стол не найден.",
  ROOM_MEMBERSHIP_REQUIRED: "У вас нет места за этим столом.",
  REQUEST_FAILED: "Так ходить нельзя.",
  AUTH_REQUIRED: "Гостевой вход истёк — обновите страницу.",
};
const explain = (error: unknown, fallback: string) =>
  (error instanceof Error ? ERRORS[error.message] : undefined) ?? fallback;

/* Неподвижный пример стола: посмотреть оформление без соперника. */
const DEMO_VIEW: DurakPlayerView = {
  phase: "defense",
  you: { id: "me", hand: [
    { id: "a", suit: "hearts", rank: 12 }, { id: "b", suit: "spades", rank: 9 }, { id: "c", suit: "clubs", rank: 13 },
    { id: "d", suit: "diamonds", rank: 14 }, { id: "e", suit: "diamonds", rank: 7 }, { id: "f", suit: "clubs", rank: 6 },
  ] },
  players: [{ id: "me", handCount: 6, connected: true }, { id: "other", handCount: 5, connected: true }],
  attackerId: "other", defenderId: "me",
  trumpCard: { id: "t", suit: "diamonds", rank: 11 }, trumpSuit: "diamonds", trumpCardAvailable: true,
  table: [
    { attack: { id: "g", suit: "spades", rank: 6 }, defense: { id: "h", suit: "spades", rank: 13 } },
    { attack: { id: "i", suit: "hearts", rank: 10 } },
  ],
  drawPileCount: 23, discardCount: 0, winnerIds: [], loserId: null,
};

export default function App() {
  const [screen, setScreen] = useState<"home" | "table">("home");
  const [demo, setDemo] = useState(false);
  const [rules, setRules] = useState(false);
  const [message, setMessage] = useState("");
  const [deadline, setDeadline] = useState<{ playerId: string; deadlineAt: number } | null>(null);
  const [roomId, setRoomId] = useState((import.meta as ImportMeta & { env?: Record<string, string> }).env?.VITE_DURAK_ROOM_ID ?? "");
  const [autoJoinRoomId, setAutoJoinRoomId] = useState<string | null>(null);
  const defaultWsUrl = `${window.location.protocol === "https:" ? "wss:" : "ws:"}//${window.location.host}/ws`;
  const wsUrl = (import.meta as ImportMeta & { env?: Record<string, string> }).env?.VITE_DURAK_WS_URL || defaultWsUrl;
  const apiUrl = (import.meta as ImportMeta & { env?: Record<string, string> }).env?.VITE_DURAK_API_URL ?? window.location.origin;
  const [guest, setGuest] = useState<GuestSession | null>(null);
  const [lobbyRooms, setLobbyRooms] = useState<LobbyRoom[]>([]);
  const [capacity, setCapacity] = useState(2);
  const [lobbyBusy, setLobbyBusy] = useState(false);
  const [connectionStatus, setConnectionStatus] = useState<"disconnected" | "connecting" | "connected" | "error">("disconnected");
  const [serverView, setServerView] = useState<DurakPlayerView | null>(null);
  const connectionRef = useRef<DurakConnection | null>(null);
  useEffect(() => {
    let cancelled = false;
    createGuestSession(apiUrl).then((session) => { if (!cancelled) setGuest(session); })
      .catch(() => { if (!cancelled) setMessage("Сервер игры не отвечает. Обновите страницу через минуту."); });
    return () => { cancelled = true; connectionRef.current?.disconnect(); };
  }, [apiUrl]);
  // Гостевой вход живёт 15 минут: пока игрок не занял место, берём новый заранее.
  useEffect(() => {
    if (!guest || screen !== "home" || autoJoinRoomId || roomId) return;
    const timer = window.setTimeout(() => {
      createGuestSession(apiUrl).then(setGuest).catch(() => undefined);
    }, 13 * 60_000); // по своим часам: часы устройства могут врать
    return () => window.clearTimeout(timer);
  }, [guest, screen, autoJoinRoomId, roomId, apiUrl]);
  const quickJoin = async () => {
    if (!guest) { setMessage("Секунду, подключаемся к серверу…"); return; }
    setLobbyBusy(true);
    try {
      const room = await quickJoinLobbyRoom(apiUrl, guest.token);
      setRoomId(room.roomId);
      setAutoJoinRoomId(room.status === "active" || room.playerCount >= room.capacity ? null : room.roomId);
      if (room.status === "active" || room.playerCount === room.capacity) {
        setMessage("Нашли стол. Подключаем партию…");
        connectToRoomWithToken(room.roomId);
      } else {
        setMessage(`Нашли открытый стол ${room.roomId.slice(0, 8)}. Ожидаем игроков (${room.playerCount}/${room.capacity}).`);
        await listLobbyRooms(apiUrl, guest.token).then(setLobbyRooms);
      }
    } catch (error) {
      setMessage(explain(error, "Быстрый поиск не удался."));
    } finally { setLobbyBusy(false); }
  };
  const refreshLobby = async () => {
    if (!guest) { setMessage("Подключаем гостевую сессию…"); return; }
    setLobbyBusy(true);
    try { setLobbyRooms(await listLobbyRooms(apiUrl, guest.token)); setMessage("Список столов обновлён."); }
    catch (error) { setMessage(explain(error, "Не удалось загрузить столы.")); }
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
    if (!guest) { setMessage("Секунду, подключаемся к серверу…"); return; }
    setLobbyBusy(true);
    try {
      const room = await createLobbyRoom(apiUrl, guest.token, capacity);
      setRoomId(room.roomId);
      setAutoJoinRoomId(room.roomId);
      setMessage(`Открытый стол создан. Ожидаем игроков (${room.playerCount}/${room.capacity}).`);
      await refreshLobby();
    } catch (error) { setMessage(explain(error, "Не удалось создать стол.")); }
    finally { setLobbyBusy(false); }
  };
  const enterPublicTable = async (targetRoomId: string) => {
    if (!guest) { setMessage("Секунду, подключаемся к серверу…"); return; }
    setLobbyBusy(true);
    try {
      const room = await joinLobbyRoom(apiUrl, guest.token, targetRoomId);
      setRoomId(room.roomId);
      setAutoJoinRoomId(room.playerCount < room.capacity ? room.roomId : null);
      if (room.playerCount < room.capacity) {
        setMessage(`Вы за столом ${room.roomId.slice(0, 8)}: ожидаем остальных игроков (${room.playerCount}/${room.capacity}).`);
      } else {
        setMessage("Все места заняты. Подключаем партию…");
        connectToRoomWithToken(room.roomId);
      }
      await refreshLobby();
    } catch (error) { setMessage(explain(error, "Не удалось войти за стол.")); }
    finally { setLobbyBusy(false); }
  };
  const enterMyTable = async () => {
    if (!guest || !roomId) { setMessage("Сначала создайте стол."); return; }
    setLobbyBusy(true);
    try {
      await enterLobbyRoom(apiUrl, guest.token, roomId);
      connectToRoomWithToken(roomId);
    } catch (error) { setMessage(explain(error, "Партия ещё не началась.")); }
    finally { setLobbyBusy(false); }
  };
  const connectToRoomWithToken = (targetRoomId: string) => {
    if (!wsUrl.trim() || !guest) { setMessage("Секунду, подключаемся к серверу…"); return; }
    connectionRef.current?.disconnect();
    const connection = new DurakConnection(wsUrl.trim(), (incoming) => {
      if ("view" in incoming) {
        setServerView(incoming.view);
        setDeadline("deadline" in incoming ? incoming.deadline ?? null : null);
        setDemo(false);
        setScreen("table");
        setMessage(incoming.type === "room.conflict" ? "Стол изменился — повторите ход." : "");
      } else if (incoming.type === "error") setMessage(ERRORS[incoming.code] ?? "Ошибка сервера: " + incoming.code);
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

  const exitTable = () => {
    connectionRef.current?.disconnect();
    connectionRef.current = null;
    setAutoJoinRoomId(null);
    if (serverView?.phase === "finished") { setRoomId(""); setServerView(null); }
    setMessage("");
    setScreen("home");
  };

  if (screen === "table" && (demo || serverView)) {
    return <>
      <MatrixRain />
      <Table view={demo ? DEMO_VIEW : serverView!} online={demo || connectionStatus === "connected"} demo={demo}
        notice={message} deadline={demo ? null : deadline}
        onAction={(action: Action) => { setMessage(""); connectionRef.current?.action(action); }}
        onExit={exitTable} onReconnect={() => connectToRoomWithToken(roomId)} />
    </>;
  }

  const waiting = lobbyRooms.find((room) => room.roomId === autoJoinRoomId);
  const openRooms = lobbyRooms.filter((room) => room.roomId !== autoJoinRoomId);
  return <>
    <MatrixRain />
    <main className="page">
      <header className="topbar">
        <Brand />
        <span className={`chip ${guest ? "live" : "off"}`}>{guest ? "В сети" : "Подключаемся"}</span>
        <button type="button" className="btn small" onClick={() => setRules(true)}>Как играть</button>
      </header>

      <section className="hero">
        <div className="hero-art" aria-hidden="true">
          <img className="hero-butterfly" src="/butterfly.webp" alt="" />
          <div className="fan">
            {([["spades", 14], ["hearts", 12], ["clubs", 13], ["diamonds", 11]] as const).map(([suit, rank]) =>
              <Card key={suit} card={{ id: suit, suit, rank }} />)}
          </div>
        </div>
        <div className="hero-copy">
          <h1>Дурак <em>онлайн</em></h1>
          <p>Классический подкидной в мире GLIKA. Без регистрации и без оплаты.</p>
          <div className="panel">
            <span className="label">Игроков за новым столом</span>
            <div className="seats" role="group" aria-label="Игроков за новым столом">
              {[2, 3, 4, 5, 6].map((count) => <button type="button" key={count} className={capacity === count ? "active" : ""}
                aria-pressed={capacity === count} onClick={() => setCapacity(count)}>{count}</button>)}
            </div>
            <button type="button" className="btn primary wide" disabled={!guest || lobbyBusy} onClick={quickJoin}>Быстрая игра</button>
            <button type="button" className="btn wide" disabled={!guest || lobbyBusy} onClick={createPublicTable}>Создать стол</button>
            {message && <p className="notice" role="status">{message}</p>}
          </div>
        </div>
      </section>

      {autoJoinRoomId && <section className="panel waiting">
        <div>
          <b>Ждём игроков за вашим столом</b>
          <small>{waiting ? `Занято мест: ${waiting.playerCount} из ${waiting.capacity}` : "Партия начнётся, когда все сядут"}</small>
        </div>
        <span className="pulse" aria-hidden="true" />
        <button type="button" className="btn small" disabled={!guest || lobbyBusy} onClick={enterMyTable}>Войти</button>
      </section>}
      {!autoJoinRoomId && serverView && roomId && <section className="panel waiting">
        <div><b>У вас идёт партия</b><small>Место за столом сохранено</small></div>
        <button type="button" className="btn small" onClick={enterMyTable}>Вернуться</button>
      </section>}

      <section className="tables">
        <div className="tables-head">
          <h2>Открытые столы</h2>
          <button type="button" className="btn small" disabled={!guest || lobbyBusy} onClick={refreshLobby}>Обновить</button>
        </div>
        {openRooms.length === 0
          ? <p className="empty">Пока никого. Создайте стол и позовите друга.</p>
          : <ul>{openRooms.map((room) => <li key={room.roomId}>
              <div><b>Стол {room.roomId.slice(0, 4).toUpperCase()}</b><small>{room.playerCount} из {room.capacity} мест занято</small></div>
              <button type="button" className="btn small" disabled={!guest || lobbyBusy} onClick={() => enterPublicTable(room.roomId)}>Сесть</button>
            </li>)}</ul>}
      </section>

      <footer>
        <span>GLIKA</span>
        <button type="button" className="link" onClick={() => { setDemo(true); setMessage(""); setScreen("table"); }}>Посмотреть пример стола</button>
      </footer>
    </main>
    {rules && <Rules onClose={() => setRules(false)} />}
  </>;
}
