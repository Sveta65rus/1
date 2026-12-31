import { useEffect, useRef, useState } from "react";
import { createGuestSession, createLobbyRoom, enterLobbyRoom, joinLobbyRoom, leaveLobbyRoom, quickJoinLobbyRoom, listLobbyRooms, setPlayerName, startLobbyRoom, DurakConnection, type DurakPlayerView, type GuestSession, type LobbyRoom, type SeatState } from "./durak-client";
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
  ROOM_CLOSED: "Стол закрыт.",
  NOT_ENOUGH_PLAYERS: "Нужно хотя бы два игрока.",
  AUTH_REQUIRED: "Гостевой вход истёк — обновите страницу.",
};
/* Хранилище может быть запрещено (приватный режим) — тогда просто не запоминаем. */
const load = (key: string) => { try { return window.localStorage.getItem(key) ?? ""; } catch { return ""; } };
const save = (key: string, value: string) => {
  try { if (value) window.localStorage.setItem(key, value); else window.localStorage.removeItem(key); } catch { /* нет хранилища */ }
};

const env = (import.meta as ImportMeta & { env?: Record<string, string> }).env ?? {};
const WS_URL = env.VITE_DURAK_WS_URL || `${window.location.protocol === "https:" ? "wss:" : "ws:"}//${window.location.host}/ws`;
const API_URL = env.VITE_DURAK_API_URL ?? window.location.origin;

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
  const [guest, setGuest] = useState<GuestSession | null>(null);
  const [lobbyRooms, setLobbyRooms] = useState<LobbyRoom[]>([]);
  const [capacity, setCapacity] = useState(2);
  const [name, setName] = useState(() => { const saved = load("durak.name"); setPlayerName(saved); return saved; });
  const rename = (value: string) => { setName(value); setPlayerName(value); save("durak.name", value); };
  const [busy, setBusy] = useState(false);
  const [status, setStatus] = useState<"disconnected" | "connecting" | "connected" | "error">("disconnected");
  const [serverView, setServerView] = useState<DurakPlayerView | null>(null);
  // мой стол переживает перезагрузку страницы: второй раз за него не сесть, а вернуться можно
  const [roomId, setRoomIdState] = useState(() => load("durak.room"));
  const [seat, setSeat] = useState<SeatState | null>(null);
  const connectionRef = useRef<DurakConnection | null>(null);
  /** Игрок сам вышел из идущей партии — не затаскивать его обратно. */
  const stayOut = useRef(false);

  const setRoomId = (id: string) => {
    save("durak.room", id);
    setRoomIdState(id);
    setSeat(null);
    stayOut.current = false;
  };

  const adopt = (session: GuestSession) => { save("durak.guest", session.token); setGuest(session); };

  useEffect(() => {
    createGuestSession(API_URL, load("durak.guest") || undefined).then(adopt)
      .catch(() => setMessage("Сервер игры не отвечает. Обновите страницу через минуту."));
    return () => connectionRef.current?.disconnect();
  }, []);

  useEffect(() => {
    const sync = (event: StorageEvent) => {
      if (event.key === "durak.room") { setRoomIdState(event.newValue ?? ""); setSeat(null); }
      if (event.key === "durak.guest" && event.newValue) {
        createGuestSession(API_URL, event.newValue).then(setGuest).catch(() => undefined);
      }
    };
    window.addEventListener("storage", sync);
    return () => window.removeEventListener("storage", sync);
  }, []);

  // Токен живёт час; продлеваем его по своим часам, номер игрока сохраняется.
  useEffect(() => {
    if (!guest) return;
    const timer = window.setTimeout(() => {
      createGuestSession(API_URL, guest.token).then(adopt).catch(() => setGuest({ ...guest }));
    }, 13 * 60_000);
    return () => window.clearTimeout(timer);
  }, [guest]);

  const closeRoom = (notice: string) => {
    connectionRef.current?.disconnect();
    connectionRef.current = null;
    setServerView(null);
    setRoomId("");
    setScreen("home");
    setMessage(notice);
  };

  const connect = (targetRoomId: string) => {
    if (!guest) return;
    connectionRef.current?.disconnect();
    const connection = new DurakConnection(WS_URL, (incoming) => {
      if ("view" in incoming) {
        setServerView(incoming.view);
        setDeadline("deadline" in incoming ? incoming.deadline ?? null : null);
        setDemo(false);
        setScreen("table");
        setMessage(incoming.type === "room.conflict" ? "Стол изменился — повторите ход." : "");
      } else if (incoming.type === "error") {
        if (incoming.code === "ROOM_NOT_FOUND") closeRoom("Стол закрыт.");
        else setMessage(ERRORS[incoming.code] ?? "Ошибка сервера: " + incoming.code);
      }
    }, setStatus, load("durak.guest") || guest.token);
    connectionRef.current = connection;
    connection.connect(targetRoomId);
  };

  // Пока сижу за столом, но ещё не играю: отмечаюсь на сервере и жду начала.
  useEffect(() => {
    if (!guest || !roomId || screen !== "home") return;
    let cancelled = false;
    let timer = 0;
    const check = async () => {
      try {
        const state = await enterLobbyRoom(API_URL, load("durak.guest") || guest.token, roomId);
        if (cancelled) return;
        setSeat(state);
        if (state.status === "active" && !stayOut.current) { connect(roomId); return; }
      } catch (error) {
        if (cancelled) return;
        if (error instanceof Error && error.message === "ROOM_CLOSED") { closeRoom(""); return; }
      }
      timer = window.setTimeout(check, 4000);
    };
    void check();
    return () => { cancelled = true; window.clearTimeout(timer); };
  }, [guest, roomId, screen]);

  // Связь пропала во время партии — подключаемся снова сами.
  useEffect(() => {
    if (screen !== "table" || demo || !roomId || (status !== "disconnected" && status !== "error")) return;
    const timer = window.setTimeout(() => connect(roomId), 3000);
    return () => window.clearTimeout(timer);
  }, [screen, demo, roomId, status]);

  const refreshLobby = async () => {
    if (!guest) return;
    try { setLobbyRooms(await listLobbyRooms(API_URL, load("durak.guest") || guest.token)); }
    catch (error) { setMessage(explain(error, "Не удалось загрузить столы.")); }
  };

  useEffect(() => {
    if (!guest || screen !== "home") return;
    void refreshLobby();
    const timer = window.setInterval(() => { void refreshLobby(); }, 8000);
    return () => window.clearInterval(timer);
  }, [guest, screen]);

  /** One lobby command at a time, with a Russian explanation when it fails. */
  const run = async (fallback: string, task: (token: string) => Promise<void>) => {
    if (!guest) { setMessage("Секунду, подключаемся к серверу…"); return; }
    setBusy(true);
    setMessage("");
    try {
      // берём общий для всех вкладок токен, чтобы из второй вкладки не сесть за свой же стол
      await task(load("durak.guest") || guest.token);
      await refreshLobby();
    }
    catch (error) { setMessage(explain(error, fallback)); }
    finally { setBusy(false); }
  };

  /** Садясь за другой стол, освобождаем место за прежним. */
  const take = async (token: string, room: LobbyRoom) => {
    if (roomId && roomId !== room.roomId) await leaveLobbyRoom(API_URL, token, roomId).catch(() => undefined);
    setServerView(null);
    setRoomId(room.roomId);
    if (room.status === "active") connect(room.roomId);
  };

  const quickJoin = () => run("Быстрый поиск не удался.", async (token) => take(token, await quickJoinLobbyRoom(API_URL, token)));
  const createTable = () => run("Не удалось создать стол.", async (token) => take(token, await createLobbyRoom(API_URL, token, capacity)));
  const sitAt = (target: string) => run("Не удалось сесть за стол.", async (token) => take(token, await joinLobbyRoom(API_URL, token, target)));
  const leaveTable = () => run("Не удалось выйти из-за стола.", async (token) => {
    await leaveLobbyRoom(API_URL, token, roomId);
    setRoomId("");
  });
  /** Покинуть идущую партию насовсем: место освобождается, карты уходят в отбой. */
  const quitGame = () => {
    connectionRef.current?.disconnect();
    connectionRef.current = null;
    stayOut.current = true;
    setScreen("home");
    setServerView(null);
    void leaveTable();
  };
  const startNow = () => run("Не удалось начать партию.", async (token) => {
    await startLobbyRoom(API_URL, token, roomId);
    connect(roomId);
  });
  const comeBack = () => { stayOut.current = false; connect(roomId); };

  const exitTable = () => {
    const finished = serverView?.phase === "finished";
    connectionRef.current?.disconnect();
    connectionRef.current = null;
    setMessage("");
    setScreen("home");
    if (demo) { setDemo(false); return; }
    if (finished) { setServerView(null); setRoomId(""); }
    else stayOut.current = true;
  };

  if (screen === "table" && (demo || serverView)) {
    return <>
      <MatrixRain />
      <Table view={demo ? DEMO_VIEW : serverView!} online={demo || status === "connected"} demo={demo}
        notice={message} deadline={demo ? null : deadline}
        onAction={(action: Action) => { setMessage(""); connectionRef.current?.action(action); }}
        onExit={exitTable} onLeave={quitGame} onReconnect={() => connect(roomId)} />
    </>;
  }

  const waiting = Boolean(roomId) && seat?.status === "waiting";
  const playing = Boolean(roomId) && seat?.status === "active";
  const openRooms = lobbyRooms.filter((room) => room.roomId !== roomId);
  return <>
    <MatrixRain />
    <main className="page">
      <header className="topbar">
        <Brand />
        <span className={`chip ${guest ? "live" : "off"}`}>{guest ? "В сети" : "Подключаемся"}</span>
        <button type="button" className="btn small" onClick={() => setRules(true)}>Как играть</button>
      </header>

      {waiting && <section className="panel waiting">
        <div>
          <b>Вы за столом. Ждём игроков</b>
          <small>Занято мест: {seat!.playerCount} из {seat!.capacity}{seat!.playerCount! >= 2 ? " — можно начинать, остальные подсядут" : ""}</small>
        </div>
        <span className="pulse" aria-hidden="true" />
        {seat!.playerCount! >= 2 && <button type="button" className="btn small primary" disabled={busy} onClick={startNow}>Начать игру</button>}
        <button type="button" className="btn small" disabled={busy} onClick={leaveTable}>Выйти из-за стола</button>
      </section>}
      {playing && <section className="panel waiting">
        <div><b>У вас идёт партия</b><small>Место сохранено. Если за столом никого не останется, он закроется</small></div>
        <button type="button" className="btn small primary" onClick={comeBack}>Вернуться</button>
        <button type="button" className="btn small danger" disabled={busy} onClick={leaveTable}>Покинуть партию</button>
      </section>}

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
            <label className="label" htmlFor="nick">Ваше имя</label>
            <input id="nick" className="nick" value={name} maxLength={16} placeholder="Как вас называть?"
              autoComplete="nickname" onChange={(event) => rename(event.target.value)} />
            <span className="label">Игроков за новым столом</span>
            <div className="seats" role="group" aria-label="Игроков за новым столом">
              {[2, 3, 4, 5, 6].map((count) => <button type="button" key={count} className={capacity === count ? "active" : ""}
                aria-pressed={capacity === count} onClick={() => setCapacity(count)}>{count}</button>)}
            </div>
            <button type="button" className="btn primary wide" disabled={!guest || busy} onClick={quickJoin}>Быстрая игра</button>
            <button type="button" className="btn wide" disabled={!guest || busy} onClick={createTable}>Создать стол</button>
            {message && <p className="notice" role="status">{message}</p>}
          </div>
        </div>
      </section>

      <section className="tables">
        <div className="tables-head">
          <h2>Открытые столы</h2>
          <button type="button" className="btn small" disabled={!guest || busy} onClick={() => { void refreshLobby(); }}>Обновить</button>
        </div>
        {openRooms.length === 0
          ? <p className="empty">Пока никого. Создайте стол и позовите друга.</p>
          : <ul>{openRooms.map((room) => <li key={room.roomId}>
              <div><b>{room.ownerName ? `Стол игрока ${room.ownerName}` : `Стол ${room.roomId.slice(0, 4).toUpperCase()}`}</b><small>{room.playerCount} из {room.capacity} мест занято{room.status === "active" ? " · игра идёт, можно подсесть" : ""}</small></div>
              <button type="button" className="btn small" disabled={!guest || busy} onClick={() => { void sitAt(room.roomId); }}>Сесть</button>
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
