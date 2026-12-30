import { useMemo, useState } from "react";

type Suit = "♠" | "♥" | "♦" | "♣";
type Card = { id: string; rank: string; suit: Suit; red: boolean };
type Mode = "throw-in" | "transfer";

const suits: Suit[] = ["♠", "♥", "♦", "♣"];
const ranks = ["6", "7", "8", "9", "10", "В", "Д", "К", "Т"];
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
  const trump = useMemo(() => makeCard("7", "♦", "trump"), []);

  const playCard = () => {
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
    setHand((current) => [...current, ...tableCards]);
    setTableCards([]);
    setMessage("Вы взяли карты со стола. Это демонстрационное действие.");
  };

  if (screen === "table") {
    return <main className="app-shell game-shell">
      <header className="topbar">
        <button className="brand compact" onClick={() => setScreen("home")}><Butterfly /><span>GLIKA <b>DURAK</b></span></button>
        <div className="room-pill"><span className="live-dot" /> ДЕМО-СТОЛ <span className="divider-dot">·</span> {mode === "throw-in" ? "ПОДКИДНОЙ" : "ПЕРЕВОДНОЙ"}</div>
        <button className="ghost-button" onClick={() => setScreen("home")}>Выйти</button>
      </header>
      <section className="game-info">
        <div><span className="eyebrow">ИГРОВОЙ СТОЛ</span><h1>Партия <em>началась</em></h1></div>
        <div className="turn-clock"><span>ВАШ ХОД</span><strong>00:30</strong></div>
      </section>
      <section className="table-felt">
        <div className="opponents">
          <div className="player-chip"><div className="avatar">A</div><div><b>Игрок 02</b><small>6 карт</small></div><span className="status-dot" /></div>
          <div className="player-chip"><div className="avatar">B</div><div><b>Игрок 03</b><small>6 карт</small></div><span className="status-dot" /></div>
        </div>
        <div className="center-table">
          <div className="deck-stack"><div className="deck-card"><Butterfly /></div><span>24</span></div>
          <div className="trump-area"><span className="table-label">КОЗЫРЬ</span><PlayingCard card={trump} small /></div>
          <div className="discard-area"><span className="table-label">НА СТОЛЕ</span><div className="table-cards">
            {tableCards.length ? tableCards.map((card) => <PlayingCard key={card.id} card={card} small />) : <div className="empty-table">Выберите карту<br />для начала атаки</div>}
          </div></div>
        </div>
        <div className="opponents bottom-opponent"><div className="player-chip"><div className="avatar">C</div><div><b>Игрок 04</b><small>6 карт</small></div><span className="status-dot" /></div></div>
      </section>
      <div className="action-status"><span className="live-dot" />{message}</div>
      <section className="hand-section">
        <div className="hand-heading"><div><span className="eyebrow">ВАША РУКА</span><h2>{hand.length} <span>карт</span></h2></div><span className="hint">Нажмите на карту, чтобы выбрать</span></div>
        <div className="hand-cards">{hand.map((card) => <PlayingCard key={card.id} card={card} selected={selected === card.id} onClick={() => setSelected(selected === card.id ? null : card.id)} />)}</div>
        <div className="game-actions">
          <button className="action-secondary" onClick={takeCards}>Взять</button>
          <button className="action-secondary" onClick={() => setMessage("Отбой доступен после полной защиты атаки.")}>Отбой</button>
          <button className="action-primary" onClick={playCard}>Положить карту <span>→</span></button>
        </div>
      </section>
      <footer className="game-footer"><span>GLIKA MATRIX TABLE</span><span>СЕТЕВАЯ ИГРА БУДЕТ ПОДКЛЮЧЕНА НА СЛЕДУЮЩЕМ ЭТАПЕ</span></footer>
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
        <div className="hero-actions"><button className="action-primary large" onClick={() => setScreen("table")}>Играть в демо <span>→</span></button><button className="action-secondary large" onClick={() => setMessage("Онлайн-комнаты подключим на следующем этапе.")}>Как играть</button></div>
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
      <div className="lobby-grid">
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
          <input className="code-input" value={roomCode} onChange={(event) => setRoomCode(event.target.value.replace(/\D/g, "").slice(0, 8))} placeholder="КОД КОМНАТЫ" inputMode="numeric" aria-label="Код комнаты" />
          <button className="text-button" onClick={() => setMessage(roomCode.length >= 4 ? "Подключение к реальным комнатам появится на следующем этапе." : "Код комнаты должен содержать не менее 4 цифр.")}>Продолжить <span>↗</span></button>
        </article>
      </div>
    </section>
    <footer className="home-footer"><span><Butterfly /> GLIKA MATRIX</span><span>ИГРАЙ ЧЕСТНО. ИГРАЙ ВМЕСТЕ.</span></footer>
  </main>;
}