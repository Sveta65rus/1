/** Всё, что можно отправить за столом. Список повторяет серверный (server/src/rooms/chat.ts). */
export const SMILEY_PRICE = 10;
export const STICKERS: Record<string, string> = {
  faster: "Быстрее!", turtle: "Черепаха", cool: "Круто", gang: "Все валим его!", what: "Что вы творите?!",
};
export const EMOJI = ["😀", "😂", "😎", "😏", "😢", "😡", "🤔", "👍", "👏", "🔥", "🤝", "🃏"];
export interface Smiley { kind: "sticker" | "emoji"; value: string; }

export function SmileyFace({ smiley }: { smiley: Smiley }) {
  return smiley.kind === "sticker"
    ? <img src={`/stickers/${smiley.value}.svg`} alt={STICKERS[smiley.value] ?? ""} />
    : <span className="emoji">{smiley.value}</span>;
}

export function Coins({ count }: { count: number }) {
  return <span className="coins" aria-label={`Бабочек: ${count}`}><img src="/butterfly-coin.svg" alt="" />{count}</span>;
}
