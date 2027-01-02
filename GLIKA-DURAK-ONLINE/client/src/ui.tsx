import { useEffect, useRef, type ReactNode } from "react";
import type { DurakCard, DurakSuit } from "./durak-client";

/* Порядок мастей в нарезанной колоде GLIKA: пики, трефы, червы, бубны. */
const DECK_ROW: Record<DurakSuit, number> = { spades: 0, clubs: 1, hearts: 2, diamonds: 3 };
export const SUIT_SIGN: Record<DurakSuit, string> = { spades: "♠", clubs: "♣", hearts: "♥", diamonds: "♦" };
export const SUIT_NAME: Record<DurakSuit, string> = { spades: "пики", clubs: "трефы", hearts: "червы", diamonds: "бубны" };
const RANK: Record<number, string> = { 11: "валет", 12: "дама", 13: "король", 14: "туз" };

export const cardImage = (card: DurakCard) => `/cards/revolutions/${DECK_ROW[card.suit] * 9 + card.rank - 6}.webp?v=9`;
export const cardName = (card: DurakCard) => `${RANK[card.rank] ?? card.rank}, ${SUIT_NAME[card.suit]}`;

export function Card({ card, className = "" }: { card: DurakCard; className?: string }) {
  return <span className={`card ${card.suit === "hearts" || card.suit === "diamonds" ? "ruby" : "silver"} ${className}`} role="img" aria-label={cardName(card)}>
    <img src={cardImage(card)} alt="" draggable={false} />
  </span>;
}

export function CardBack({ className = "" }: { className?: string }) {
  return <img className={`card ${className}`} src="/cards/revolutions/back.webp?v=9" alt="" draggable={false} />;
}

export function Lock() {
  return <svg className="lock" viewBox="0 0 16 16" role="img" aria-label="Приватный стол">
    <path d="M4.5 7V5a3.5 3.5 0 0 1 7 0v2" fill="none" stroke="currentColor" strokeWidth="1.6" />
    <rect x="3" y="7" width="10" height="7.5" rx="1.5" fill="currentColor" />
  </svg>;
}

/** Инструкция, всплывающая над кнопкой при наведении мышью или переходе клавишей Tab. */
export function Hint({ id, text, children }: { id: string; text: ReactNode; children: ReactNode }) {
  return <span className="hint">{children}<span className="hint-text" id={id} role="tooltip">{text}</span></span>;
}

export function Brand({ onClick }: { onClick?: () => void }) {
  return <button type="button" className="brand" onClick={onClick}>
    <img src="/butterfly.webp" alt="" /><span>GLIKA <b>DURAK</b></span>
  </button>;
}

/** Струи знаков за всей страницей; при «уменьшить движение» — неподвижный кадр. */
export function MatrixRain() {
  const ref = useRef<HTMLCanvasElement>(null);
  useEffect(() => {
    const canvas = ref.current!;
    const ctx = canvas.getContext("2d")!;
    const glyphs = "ｱｲｳｴｵｶｷｸｹｺｻｼｽｾｿﾀﾁﾂﾃﾄﾅﾆﾇﾈﾉﾊﾋﾌﾍﾎ0123456789Z:=*+-<>";
    const cell = 16;
    const still = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    let columns: { pos: number; speed: number; tail: number }[] = [];
    let width = 0, height = 0, frame = 0, last = 0;
    const stream = (pos: number) => ({ pos, speed: 5 + Math.random() * 11, tail: 8 + Math.floor(Math.random() * 18) });
    const draw = (dt: number) => {
      ctx.clearRect(0, 0, width, height);
      ctx.font = "14px monospace";
      const rows = Math.ceil(height / cell);
      columns.forEach((column, x) => {
        column.pos += column.speed * dt;
        if (column.pos - column.tail > rows) columns[x] = stream(-Math.random() * rows);
        const top = Math.floor(column.pos);
        for (let j = 0; j < column.tail; j += 1) {
          const y = top - j;
          if (y < 0 || y >= rows) continue;
          ctx.fillStyle = j === 0 ? "rgba(200,255,214,.9)" : `rgba(0,255,90,${0.5 * (1 - j / column.tail)})`;
          ctx.fillText(glyphs[(x * 31 + y * 17 + (j < 3 ? top : 0)) % glyphs.length]!, x * cell, (y + 1) * cell);
        }
      });
    };
    const resize = () => {
      if (window.innerWidth === width && Math.abs(window.innerHeight - height) < 120) return;
      width = canvas.width = window.innerWidth;
      height = canvas.height = window.innerHeight;
      columns = Array.from({ length: Math.ceil(width / cell) }, () => stream(Math.random() * (height / cell) * 1.5));
      draw(0);
    };
    const loop = (time: number) => {
      if (time - last >= 60) { draw(last ? Math.min((time - last) / 1000, 0.2) : 0); last = time; }
      frame = requestAnimationFrame(loop);
    };
    resize();
    window.addEventListener("resize", resize);
    if (!still) frame = requestAnimationFrame(loop);
    return () => { cancelAnimationFrame(frame); window.removeEventListener("resize", resize); };
  }, []);
  return <canvas ref={ref} className="matrix" aria-hidden="true" />;
}

export function Rules({ onClose }: { onClose: () => void }) {
  return <div className="overlay" onClick={onClose}>
    <div className="dialog rules" role="dialog" aria-modal="true" aria-label="Как играть" onClick={(event) => event.stopPropagation()}>
      <h2>Как играть</h2>
      <ul>
        <li>Колода 36 карт, при 2–5 игроках на руки по 6, при шести — по 5.</li>
        <li>Атакующий ходит любой картой. Защищающийся бьёт старшей той же масти или козырем.</li>
        <li>Подкидывать можно только те достоинства, что уже лежат на столе.</li>
        <li>Всё побито — тот, кто ходил, нажимает «Бито». Не можете отбиться — «Беру».</li>
        <li>После «Беру» и «Бито» остальные ещё 5 секунд могут подкинуть карты.</li>
        <li>Карту можно сыграть двойным нажатием или перетащить на стол.</li>
        <li>Проигрывает тот, кто последним остался с картами.</li>
        <li>Начать можно вдвоём. Кто сел во время партии, играет со следующей.</li>
        <li>Новому игроку — 200 бабочек. Победа приносит 20, поражение 10; кто бросил партию — ничего.</li>
        <li>Смайлик за столом стоит 10 бабочек.</li>
        <li>GlikaVIP: переводной режим (пока ничего не побито, переведите атаку картой того же достоинства) и второй козырь — он лежит под основным и открывается последней картой. Разные козыри друг друга не бьют.</li>
        <li>Китайский (GlikaVIP, 2–4 игрока): на руках по 3 карты, козырь всегда бубны, трефы бьются только трефами, дама пик бьёт всё и уходит в биту.</li>
        <li>Не бьёте — берёте одну нижнюю карту. Карт на столе столько, сколько игроков в круге, — бита. Выйти из игры можно только когда круг закончен.</li>
        <li>Быстрая игра: несколько карт подряд одной масти за ход или «под низ» — на одну младше нижней.</li>
        <li>На ход даётся 15 секунд. Не успели в защите — карты забираются сами. За 5 секунд до конца вашего хода звучит сигнал; его можно выключить кнопкой со значком динамика.</li>
      </ul>
      <button type="button" className="btn primary" onClick={onClose}>Понятно</button>
    </div>
  </div>;
}
