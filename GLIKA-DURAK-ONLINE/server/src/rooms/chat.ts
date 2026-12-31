/** Players talk in smileys; VIP tables also allow a word or two. */
export const SMILEY_PRICE = 10;
export const CHAT_PAUSE_MS = 3_000;

export const VIP_PAUSE_MS = 1_000;
export type ChatKind = "sticker" | "emoji" | "text";

const ALLOWED: Record<Exclude<ChatKind, "text">, readonly string[]> = {
  sticker: ["faster", "turtle", "cool", "gang", "what"],
  emoji: ["😀", "😂", "😎", "😏", "😢", "😡", "🤔", "👍", "👏", "🔥", "🤝", "🃏"],
};

/** The smiley as it may be shown to others, or null if it is not one of ours. */
export function cleanChat(kind: unknown, value: unknown): { kind: ChatKind; value: string } | null {
  // Words are for VIP tables only (the gateway checks that): one or two, short.
  if (kind === "text" && typeof value === "string" && value.length <= 200) {
    const words = value.replace(/\p{C}/gu, " ").trim().split(/\s+/u).filter(Boolean);
    const text = words.join(" ");
    return words.length >= 1 && words.length <= 2 && [...text].length <= 24 ? { kind, value: text } : null;
  }
  if ((kind !== "sticker" && kind !== "emoji") || typeof value !== "string") return null;
  return ALLOWED[kind].includes(value) ? { kind, value } : null;
}
