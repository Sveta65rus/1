import { useEffect, useRef, useState } from "react";
import { createGuestSession, createLobbyRoom, enterLobbyRoom, joinLobbyRoom, leaveLobbyRoom, quickJoinLobbyRoom, listLobbyRooms, setPlayerName, startLobbyRoom, saveProfile, deleteProfile, redeemVipPass, DurakConnection, type DurakPlayerView, type GuestSession, type LobbyRoom, type SeatState, type Profile, type TableOptions } from "./durak-client";
import { Table, type Action } from "./Table";
import { Brand, Card, Hint, Lock, MatrixRain, Rules } from "./ui";
import { Coins, type Smiley } from "./smileys";

const VPN_URL = "https://glika.ru/vpn/";
/* из VIP-блока человек попадает сразу на вход в кабинет с инструкцией */
const VIP_URL = `${VPN_URL}?from=durak#login`;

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
  WRONG_CODE: "Неверный пароль.",
  CHAT_TOO_FAST: "Не так быстро.",
  CHAT_VIP_ONLY: "Сообщения доступны только за столами GlikaVIP.",
  VIP_REQUIRED: "Это стол GlikaVIP — доступ для пользователей Безопасного интернета.",
  PASS_INVALID: "Пропуск в VIP устарел — нажмите кнопку в личном кабинете ещё раз.",
  PASS_USED: "Этот пропуск уже использован — получите новый в личном кабинете.",
  NOT_ENOUGH_BUTTERFLIES: "Не хватает бабочек: смайлик стоит 10.",
  TOO_MANY_CODES: "Слишком много попыток. Подождите 10 минут.",
  INVALID_CODE: "Пароль — ровно 4 цифры.",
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

/** Гость по умолчанию; с сохранённым кодом профиля — тот же игрок, что и раньше. */
async function signIn(token?: string): Promise<GuestSession> {
  const key = load("durak.key");
  try { return await createGuestSession(API_URL, token, key || undefined); }
  catch (error) {
    if (!key || !(error instanceof Error) || error.message !== "GUEST_AUTH_404") throw error;
    save("durak.key", "");
    return createGuestSession(API_URL, token);
  }
}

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
  const [locked, setLocked] = useState(false);
  const [vipTable, setVipTable] = useState(false);
  const [vipMode, setVipMode] = useState<"throw-in" | "transfer" | "chinese">("throw-in");
  const [packs, setPacks] = useState<0 | 1 | 2>(1);
  const [singleCard, setSingleCard] = useState(false);
  const [fastGame, setFastGame] = useState(false);
  const [secondTrump, setSecondTrump] = useState(false);
  const [newCode, setNewCode] = useState("");
  /** Пароль моего приватного стола — чтобы продиктовать друзьям. */
  const [myCode, setMyCode] = useState(() => load("durak.code"));
  const [asked, setAsked] = useState<{ roomId: string; code: string } | null>(null);
  /** Приглашение из ссылки друга: #t=стол&c=пароль (после # на сервер не уходит). */
  const invite = useRef(new URLSearchParams(window.location.hash.slice(1)));
  /** Игрок сам вышел из идущей партии — не затаскивать его обратно. */
  const stayOut = useRef(false);

  const setRoomId = (id: string) => {
    save("durak.room", id);
    setRoomIdState(id);
    setSeat(null);
    save("durak.code", "");
    setMyCode("");
    stayOut.current = false;
  };

  const [profile, setProfile] = useState<Profile | null>(null);
  /** Смайлики над игроками; каждый гаснет через 4 секунды. */
  const [bubbles, setBubbles] = useState<Record<string, Smiley & { id: number }>>({});
  const bubbleId = useRef(0);
  const showBubble = (from: string, smiley: Smiley) => {
    const id = ++bubbleId.current;
    setBubbles((current) => ({ ...current, [from]: { ...smiley, id } }));
    window.setTimeout(() => setBubbles((current) => {
      if (current[from]?.id !== id) return current;
      const { [from]: _gone, ...rest } = current;
      return rest;
    }), 4000);
  };
  const [account, setAccount] = useState<"show" | "enter" | "delete" | "logout" | null>(null);
  const [typedKey, setTypedKey] = useState("");
  const [accountNote, setAccountNote] = useState("");

  const adopt = (session: GuestSession) => { save("durak.guest", session.token); setGuest(session); };

  useEffect(() => {
    signIn(load("durak.guest") || undefined).then(adopt)
      .catch(() => setMessage("Сервер игры не отвечает. Обновите страницу через минуту."));
    return () => connectionRef.current?.disconnect();
  }, []);

  useEffect(() => {
    const sync = (event: StorageEvent) => {
      if (event.key === "durak.room") { setRoomIdState(event.newValue ?? ""); setSeat(null); }
      if (event.key === "durak.guest" && event.newValue) {
        signIn(event.newValue).then(setGuest).catch(() => undefined);
      }
    };
    window.addEventListener("storage", sync);
    return () => window.removeEventListener("storage", sync);
  }, []);

  // Токен живёт час; продлеваем его по своим часам, номер игрока сохраняется.
  useEffect(() => {
    if (!guest) return;
    const timer = window.setTimeout(() => {
      signIn(guest.token).then(adopt).catch(() => setGuest({ ...guest }));
    }, 13 * 60_000);
    return () => window.clearTimeout(timer);
  }, [guest]);

  /** Запоминает имя (с первым именем заводится профиль) и обновляет счёт. */
  const syncProfile = async () => {
    if (!guest) return;
    try {
      const saved = await saveProfile(API_URL, load("durak.guest") || guest.token, load("durak.name"));
      if (saved?.key) save("durak.key", saved.key);
      if (saved && !load("durak.name")) rename(saved.name);
      setProfile(saved);
    } catch { /* без профиля играть всё равно можно */ }
  };

  useEffect(() => {
    if (screen === "home") void syncProfile();
  }, [guest?.userId, screen]);

  const openAccount = (view: "show" | "enter" | "delete" | "logout") => { setAccountNote(""); setTypedKey(""); setAccount(view); };

  const copyKey = async () => {
    try { await navigator.clipboard.writeText(load("durak.key")); setAccountNote("Код скопирован."); }
    catch { setAccountNote("Не получилось скопировать — перепишите код."); }
  };

  const restoreProfile = async () => {
    const key = typedKey.toUpperCase().replace(/[^0-9A-Z]/g, "").match(/.{1,4}/g)?.join("-") ?? "";
    setBusy(true);
    setAccountNote("");
    try {
      const session = await createGuestSession(API_URL, undefined, key);
      if (roomId && guest) await leaveLobbyRoom(API_URL, load("durak.guest") || guest.token, roomId).catch(() => undefined);
      save("durak.key", key);
      save("durak.guest", session.token);
      save("durak.name", "");
      save("durak.room", "");
      save("durak.code", "");
      window.location.reload();
    } catch (error) {
      setAccountNote(error instanceof Error && error.message === "GUEST_AUTH_404" ? "Такого кода нет." : "Не получилось, попробуйте через минуту.");
      setBusy(false);
    }
  };

  /* Этот компьютер забывает игрока; сам профиль остаётся на сервере и открывается по коду. */
  const logout = async () => {
    setBusy(true);
    if (roomId && guest) await leaveLobbyRoom(API_URL, load("durak.guest") || guest.token, roomId).catch(() => undefined);
    for (const key of ["durak.key", "durak.guest", "durak.name", "durak.room", "durak.code"]) save(key, "");
    window.location.reload();
  };

  const removeProfile = async () => {
    if (!guest) return;
    try {
      await deleteProfile(API_URL, load("durak.guest") || guest.token);
      save("durak.key", "");
      rename("");
      setProfile(null);
      setAccount(null);
    } catch { setAccountNote("Не получилось удалить профиль."); }
  };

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
      } else if (incoming.type === "chat") {
        showBubble(incoming.from, { kind: incoming.kind, value: incoming.value });
      } else if (incoming.type === "wallet") {
        setMessage("");
        setProfile((current) => current && { ...current, butterflies: incoming.butterflies });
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
    if (!guest || !roomId || (screen !== "home" && serverView?.phase !== "finished")) return;
    let cancelled = false;
    let timer = 0;
    const check = async () => {
      try {
        const state = await enterLobbyRoom(API_URL, load("durak.guest") || guest.token, roomId);
        if (cancelled) return;
        setSeat(state);
        if (screen === "home" && state.status === "active" && !stayOut.current) { connect(roomId); return; }
      } catch (error) {
        if (cancelled) return;
        if (error instanceof Error && error.message === "ROOM_CLOSED") { closeRoom(""); return; }
      }
      timer = window.setTimeout(check, 4000);
    };
    void check();
    return () => { cancelled = true; window.clearTimeout(timer); };
  }, [guest, roomId, screen, serverView?.phase]);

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
    // начатый стол: сервер скажет, играю я или жду следующей партии
  };

  const quickJoin = () => run("Быстрый поиск не удался.", async (token) => take(token, await quickJoinLobbyRoom(API_URL, token)));
  const chineseTable = Boolean(profile?.vip) && vipTable && vipMode === "chinese";
  const createTable = () => {
    if (locked && newCode.length !== 4) { setMessage(ERRORS.INVALID_CODE!); return; }
    void run("Не удалось создать стол.", async (token) => {
      const options: TableOptions = profile?.vip && vipTable
        ? vipMode === "chinese"
          ? { vip: true, mode: vipMode, chinese: { packs, single: packs > 0 && singleCard, fast: fastGame } }
          : { vip: true, mode: vipMode, secondTrump } : {};
      await take(token, await createLobbyRoom(API_URL, token, options.mode === "chinese" ? Math.min(capacity, 4) : capacity, locked ? newCode : undefined, options));
      if (locked) { save("durak.code", newCode); setMyCode(newCode); }
    });
  };
  const sitAt = (target: string, code?: string) => run("Не удалось сесть за стол.", async (token) => {
    try { await take(token, await joinLobbyRoom(API_URL, token, target, code)); }
    catch (error) {
      if (error instanceof Error && error.message === "WRONG_CODE") setAsked((current) => current ?? { roomId: target, code: "" });
      throw error;
    }
    if (code) { save("durak.code", code); setMyCode(code); }
    setAsked(null);
  });

  // Пришли по кнопке из кабинета или бота — открываем GlikaVIP.
  useEffect(() => {
    const pass = invite.current.get("vip");
    if (!guest || !pass) return;
    invite.current = new URLSearchParams();
    window.history.replaceState(null, "", window.location.pathname + window.location.search);
    void run("Не удалось открыть GlikaVIP.", async (token) => {
      const open = await redeemVipPass(API_URL, token, pass);
      await syncProfile();
      setVipTable(open);
      setMessage(open ? "Добро пожаловать в GlikaVIP!" : "Подписка не активна — VIP пока закрыт.");
    });
  }, [guest]);

  // Пришли по приглашению — садимся сразу; без верного пароля спрашиваем его.
  useEffect(() => {
    const target = invite.current.get("t");
    if (!guest || !target) return;
    const code = invite.current.get("c") ?? undefined;
    invite.current = new URLSearchParams();
    window.history.replaceState(null, "", window.location.pathname + window.location.search);
    if (target === roomId) return;
    void sitAt(target, code);
  }, [guest]);

  const inviteFriend = async () => {
    const link = new URL(window.location.pathname, window.location.origin);
    link.hash = new URLSearchParams({ t: roomId, ...(myCode ? { c: myCode } : {}) }).toString();
    const text = `Сыграем в дурака? Садись за мой стол в GLIKA Durak.${myCode ? ` Пароль: ${myCode}` : ""}`;
    try {
      if (navigator.share) await navigator.share({ title: "GLIKA Durak", text, url: link.href });
      else {
        await navigator.clipboard.writeText(`${text} ${link.href}`);
        setMessage("Приглашение скопировано — отправьте его другу.");
      }
    } catch (error) {
      if (error instanceof Error && error.name === "AbortError") return;
      setMessage(`Отправьте другу ссылку: ${link.href}`);
    }
  };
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
    if (finished) { setServerView(null); void leaveTable(); }
    else stayOut.current = true;
  };

  if (screen === "table" && (demo || serverView)) {
    return <>
      <MatrixRain />
      <Table view={demo ? DEMO_VIEW : serverView!} online={demo || status === "connected"} demo={demo}
        notice={message} deadline={demo ? null : deadline}
        onAction={(action: Action) => { setMessage(""); connectionRef.current?.action(action); }}
        onExit={exitTable} onLeave={quitGame} onReconnect={() => connect(roomId)}
        canAgain={(seat?.playerCount ?? 0) >= 2} onAgain={startNow}
        bubbles={demo ? {} : bubbles} butterflies={profile?.butterflies ?? null} vip={!demo && Boolean(seat?.vip)} transferGame={!demo && seat?.mode === "transfer"}
        onSmiley={(smiley) => { setMessage(""); connectionRef.current?.chat(smiley.kind, smiley.value); }} />
    </>;
  }

  const waiting = Boolean(roomId) && seat?.status === "waiting";
  const playing = Boolean(roomId) && seat?.status === "active";
  const queued = Boolean(roomId) && seat?.status === "queued";
  const over = Boolean(roomId) && seat?.status === "over";
  const openRooms = lobbyRooms.filter((room) => room.roomId !== roomId);
  const places = seat?.playerCount ? `${seat.playerCount} из ${seat.capacity} мест занято` : "";
  const enough = (seat?.playerCount ?? 0) >= 2;
  const leaveButton = <button type="button" className="btn small" disabled={busy} onClick={leaveTable}>Выйти из-за стола</button>;
  /* Мой стол — первая строка списка: состояние и действия в одном месте. */
  const mine = roomId && <li className="mine">
    <div>
      <b>{myCode && <Lock />}Ваш стол{seat?.vip && <span className="vip-tag">VIP</span>}</b>
      {seat?.vip && <small>{seat.mode === "chinese" ? "Китайский" : seat.mode === "transfer" ? "Переводной" : "Подкидной"}{seat.secondTrump ? " · два козыря" : ""}</small>}
      <small>{waiting ? `${places} · ${enough ? "можно начинать" : "ждём игроков"}`
        : queued ? `${places} · идёт партия, вы играете со следующей`
        : over ? `${places} · партия окончена`
        : playing ? "Идёт ваша партия, место сохранено"
        : "Проверяем ваше место…"}</small>
      {myCode && <small>Пароль для друзей: <strong>{myCode}</strong></small>}
    </div>
    <div className="row-actions">
      {(waiting || over) && enough && <button type="button" className="btn small primary" disabled={busy} onClick={startNow}>{over ? "Войти в игру" : "Начать игру"}</button>}
      {playing && <button type="button" className="btn small primary" onClick={comeBack}>Вернуться</button>}
      {(seat?.playerCount ?? 0) < (seat?.capacity ?? 0) && <button type="button" className="btn small" onClick={() => { void inviteFriend(); }}>Позвать друга</button>}
      {playing ? <button type="button" className="btn small danger" disabled={busy} onClick={leaveTable}>Покинуть партию</button> : leaveButton}
    </div>
  </li>;
  const tables = <section className="tables">
    <div className="tables-head">
      <h2>Открытые столы</h2>
      <button type="button" className="btn small" disabled={!guest || busy} onClick={() => { void refreshLobby(); }}>Обновить</button>
    </div>
    {!mine && openRooms.length === 0
      ? <p className="empty">Пока никого. Создайте стол и позовите друга.</p>
      : <ul>
          {mine}
          {openRooms.map((room) => <li key={room.roomId}>
            <div><b>{room.private && <Lock />}{room.ownerName ? `Стол игрока ${room.ownerName}` : `Стол ${room.roomId.slice(0, 4).toUpperCase()}`}{room.vip && <span className="vip-tag">VIP</span>}</b><small>{room.playerCount} из {room.capacity} мест занято{room.vip ? ` · ${room.mode === "chinese" ? "китайский" : room.mode === "transfer" ? "переводной" : "подкидной"}${room.secondTrump ? ", два козыря" : ""}` : ""}{room.status === "active" ? " · идёт партия, сядете в следующую" : ""}</small></div>
            <button type="button" className="btn small" disabled={!guest || busy}
              onClick={() => { if (room.private) { setMessage(""); setAsked({ roomId: room.roomId, code: "" }); } else void sitAt(room.roomId); }}>Сесть</button>
          </li>)}
        </ul>}
    {roomId && message && <p className="notice" role="status">{message}</p>}
  </section>;
  return <>
    <MatrixRain />
    <main className="page">
      <header className="topbar">
        <Brand />
        <span className={`chip ${guest ? "live" : "off"}`}>{guest ? "В сети" : "Подключаемся"}</span>
        <button type="button" className="btn small" onClick={() => setRules(true)}>Как играть</button>
      </header>

      {roomId && tables}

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
              autoComplete="nickname" onChange={(event) => rename(event.target.value)}
              onBlur={() => { void syncProfile(); }} onKeyDown={(event) => { if (event.key === "Enter") event.currentTarget.blur(); }} />
            <div className="profile">
              {profile && <small><Coins count={profile.butterflies} /> · партий: <strong>{profile.games}</strong> · остались в дураках: <strong>{profile.losses}</strong></small>}
              <div>
                {profile && load("durak.key") && <Hint id="hint-show" text={<>
                  <b>Как перенести профиль</b>
                  <ol><li>Нажмите «Код переноса» и скопируйте код.</li><li>На другом устройстве откройте игру и нажмите «У меня есть код».</li><li>Вставьте код — вернутся имя, счёт и бабочки.</li></ol>
                  Никому не показывайте код.</>}>
                  <button type="button" className="link" aria-describedby="hint-show" onClick={() => openAccount("show")}>Код переноса</button></Hint>}
                <Hint id="hint-enter" text={<>
                  <b>Как открыть свой профиль здесь</b>
                  <ol><li>Нажмите «У меня есть код».</li><li>Введите 20 знаков кода переноса.</li><li>Нажмите «Открыть профиль».</li></ol>
                  Профиль, открытый сейчас, заменится: сначала сохраните его код.</>}>
                  <button type="button" className="link" aria-describedby="hint-enter" disabled={!guest} onClick={() => openAccount("enter")}>У меня есть код</button></Hint>
                {profile && <Hint id="hint-logout" text={<>
                  <b>Как выйти и передать компьютер другому</b>
                  <ol><li>Нажмите «Выйти из профиля».</li><li>Скопируйте свой код переноса — без него не вернуться.</li><li>Нажмите «Выйти».</li><li>Другой игрок вписывает имя или открывает свой профиль по коду.</li></ol>
                  Были в VIP — выйдите и из кабинета на glika.ru/vpn.</>}>
                  <button type="button" className="link" aria-describedby="hint-logout" onClick={() => openAccount("logout")}>Выйти из профиля</button></Hint>}
                {profile && <Hint id="hint-delete" text={<>
                  <b>Удаление — навсегда</b><br />Имя, счёт и бабочки исчезнут, код переноса перестанет работать. Чтобы просто сменить игрока, нажмите «Выйти из профиля».</>}>
                  <button type="button" className="link" aria-describedby="hint-delete" onClick={() => openAccount("delete")}>Удалить профиль</button></Hint>}
              </div>
            </div>
            <span className="label">Игроков за новым столом</span>
            <div className="seats" role="group" aria-label="Игроков за новым столом">
              {[2, 3, 4, 5, 6].map((count) => {
                const active = (chineseTable ? Math.min(capacity, 4) : capacity) === count;
                return <button type="button" key={count} className={active ? "active" : ""} disabled={chineseTable && count > 4}
                  aria-pressed={active} onClick={() => setCapacity(count)}>{count}</button>;
              })}
            </div>
            <button type="button" className="btn primary wide" disabled={!guest || busy} onClick={quickJoin}>Быстрая игра</button>
            <div className="vip-box">
              <b>Glika<em>VIP</em></b>
              {profile?.vip ? <>
                <label className="check">
                  <input type="checkbox" checked={vipTable} onChange={(event) => setVipTable(event.target.checked)} />
                  Создать VIP-стол
                </label>
                {vipTable && <>
                  <div className="seats three" role="group" aria-label="Режим игры">
                    {([["throw-in", "Подкидной"], ["transfer", "Переводной"], ["chinese", "Китайский"]] as const).map(([value, title]) =>
                      <button type="button" key={value} className={vipMode === value ? "active" : ""} aria-pressed={vipMode === value}
                        onClick={() => setVipMode(value)}>{title}</button>)}
                  </div>
                  {vipMode === "chinese" ? <>
                    <span className="label">Закрытых троек у игрока</span>
                    <div className="seats three" role="group" aria-label="Закрытых троек">
                      {([0, 1, 2] as const).map((count) => <button type="button" key={count} className={packs === count ? "active" : ""}
                        aria-pressed={packs === count} onClick={() => setPacks(count)}>{count}</button>)}
                    </div>
                    {packs > 0 && <label className="check">
                      <input type="checkbox" checked={singleCard} onChange={(event) => setSingleCard(event.target.checked)} />
                      Открывать по одной вслепую
                    </label>}
                    <label className="check">
                      <input type="checkbox" checked={fastGame} onChange={(event) => setFastGame(event.target.checked)} />
                      Быстрая игра
                    </label>
                    <small>До четырёх игроков</small>
                  </> : <label className="check">
                    <input type="checkbox" checked={secondTrump} onChange={(event) => setSecondTrump(event.target.checked)} />
                    Второй козырь
                  </label>}
                </>}
                <small>Смайлики бесплатно и короткие сообщения</small>
              </> : <small>Переводной и китайский дурак, второй козырь, смайлики без бабочек и свои сообщения — для пользователей Безопасного интернета.{" "}
                <a href={VIP_URL} target="_blank" rel="noopener noreferrer">Получить доступ в личном кабинете</a></small>}
            </div>
            <label className="check">
              <input type="checkbox" checked={locked} onChange={(event) => setLocked(event.target.checked)} />
              Приватный стол с паролем
            </label>
            {locked && <input className="nick" aria-label="Пароль из 4 цифр" placeholder="4 цифры" inputMode="numeric" autoComplete="off"
              maxLength={4} value={newCode} onChange={(event) => setNewCode(event.target.value.replace(/\D/g, "").slice(0, 4))} />}
            <button type="button" className="btn wide" disabled={!guest || busy} onClick={createTable}>Создать стол</button>
            {message && <p className="notice" role="status">{message}</p>}
          </div>
        </div>
      </section>

      {!roomId && tables}

      <a className="btn wide vpn" href={VPN_URL} target="_blank" rel="noopener noreferrer">Безопасный интернет от GLIKA</a>

      <footer>
        <span>GLIKA</span>
        <button type="button" className="link" onClick={() => { setDemo(true); setMessage(""); setScreen("table"); }}>Посмотреть пример стола</button>
      </footer>
    </main>
    {rules && <Rules onClose={() => setRules(false)} />}
    {account && <div className="overlay" onClick={() => setAccount(null)}>
      <form className="dialog leave" role="dialog" aria-modal="true" aria-label="Профиль" onClick={(event) => event.stopPropagation()}
        onSubmit={(event) => { event.preventDefault(); if (account === "enter") void restoreProfile(); }}>
        {account === "show" && <>
          <h2>Код переноса</h2>
          <p className="key">{load("durak.key")}</p>
          <p className="notice">Введите его на другом устройстве, чтобы вернуть имя и счёт: там нажмите «У меня есть код» и вставьте его. Никому не показывайте: кто знает код, тот играет под вашим профилем.</p>
          <button type="button" className="btn primary wide" onClick={() => { void copyKey(); }}>Скопировать</button>
        </>}
        {account === "enter" && <>
          <h2>Введите код</h2>
          <p className="notice">Код берут на прежнем устройстве: кнопка «Код переноса» под именем.</p>
          {profile && <p className="notice">Нынешний профиль на этом устройстве заменится. Чтобы не потерять его, сначала сохраните его код.</p>}
          <input className="nick" aria-label="Код переноса" placeholder="XXXX-XXXX-XXXX-XXXX-XXXX" autoComplete="off" autoFocus
            maxLength={40} value={typedKey} onChange={(event) => setTypedKey(event.target.value)} />
          <button type="submit" className="btn primary wide" disabled={busy || typedKey.replace(/[^0-9a-z]/gi, "").length !== 20}>Открыть профиль</button>
        </>}
        {account === "logout" && <>
          <h2>Выйти из профиля?</h2>
          {load("durak.key") ? <>
            <p className="notice">Чтобы вернуться к своему имени и бабочкам, сохраните код переноса. Без него профиль не открыть.</p>
            <p className="key">{load("durak.key")}</p>
            <button type="button" className="btn wide" onClick={() => { void copyKey(); }}>Скопировать код</button>
          </> : <p className="notice">Код этого профиля здесь не сохранён — вернуться к нему будет нельзя.</p>}
          <button type="button" className="btn primary wide" disabled={busy} onClick={() => { void logout(); }}>Выйти</button>
          <p className="notice">После выхода другой игрок впишет своё имя или откроет свой профиль по коду.{profile?.vip && " Из кабинета GlikaVPN выходят отдельно, на сайте glika.ru/vpn."}</p>
        </>}
        {account === "delete" && <>
          <h2>Удалить профиль?</h2>
          <p className="notice">Имя, счёт и бабочки исчезнут навсегда, код переноса перестанет работать. Начнёте заново.</p>
          <button type="button" className="btn wide danger" onClick={() => { void removeProfile(); }}>Удалить</button>
        </>}
        {accountNote && <p className="notice" role="status">{accountNote}</p>}
        <button type="button" className="link" onClick={() => setAccount(null)}>Закрыть</button>
      </form>
    </div>}
    {asked && <div className="overlay" onClick={() => setAsked(null)}>
      <form className="dialog leave" role="dialog" aria-modal="true" aria-label="Пароль стола" onClick={(event) => event.stopPropagation()}
        onSubmit={(event) => { event.preventDefault(); if (asked.code.length === 4) void sitAt(asked.roomId, asked.code); }}>
        <h2>Пароль стола</h2>
        <input className="nick" aria-label="Пароль из 4 цифр" placeholder="4 цифры" inputMode="numeric" autoComplete="off" autoFocus
          maxLength={4} value={asked.code} onChange={(event) => setAsked({ ...asked, code: event.target.value.replace(/\D/g, "").slice(0, 4) })} />
        {message && <p className="notice" role="status">{message}</p>}
        <button type="submit" className="btn primary wide" disabled={busy || asked.code.length !== 4}>Сесть</button>
        <button type="button" className="link" onClick={() => setAsked(null)}>Отмена</button>
      </form>
    </div>}
  </>;
}
