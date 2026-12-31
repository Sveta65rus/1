/** Players talk in smileys only: no free text, so there is nothing to moderate. */
export const SMILEY_PRICE = 10;
export const CHAT_PAUSE_MS = 3_000;

export type ChatKind = "sticker" | "emoji";

const ALLOWED: Record<ChatKind, readonly string[]> = {
  sticker: ["faster", "turtle", "cool", "gang", "what"],
  emoji: ["😀", "😂", "😎", "😏", "😢", "😡", "🤔", "👍", "👏", "🔥", "🤝", "🃏"],
};

/** The smiley as it may be shown to others, or null if it is not one of ours. */
export function cleanChat(kind: unknown, value: unknown): { kind: ChatKind; value: string } | null {
  if ((kind !== "sticker" && kind !== "emoji") || typeof value !== "string") return null;
  return ALLOWED[kind].includes(value) ? { kind, value } : null;
}
