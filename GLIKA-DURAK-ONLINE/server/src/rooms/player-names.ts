/**
 * Display names chosen by players. Presentation only: identity stays in the signed
 * token. Kept in memory — every client sends its name again when it reconnects.
 */
const MAX_LENGTH = 16;
const MAX_ENTRIES = 10_000;

export function cleanName(value: unknown): string {
  if (typeof value !== "string") return "";
  const visible = value.slice(0, 200).replace(/\p{C}/gu, "").replace(/\s+/gu, " ").trim();
  return [...visible].slice(0, MAX_LENGTH).join("").trim();
}

export class PlayerNames {
  private readonly names = new Map<string, string>();

  /** undefined leaves the name as it was; an empty string removes it. */
  set(userId: string, value: unknown): void {
    if (typeof value !== "string") return;
    const name = cleanName(value);
    this.names.delete(userId);
    if (!name) return;
    if (this.names.size >= MAX_ENTRIES) this.names.delete(this.names.keys().next().value!);
    this.names.set(userId, name);
  }

  get(userId: string): string | undefined {
    return this.names.get(userId);
  }

  decorate<V extends { readonly players: readonly { readonly id: string }[] }>(view: V): V {
    return {
      ...view,
      players: view.players.map((player) => {
        const name = this.names.get(player.id);
        return name ? { ...player, name } : player;
      }),
    };
  }
}
