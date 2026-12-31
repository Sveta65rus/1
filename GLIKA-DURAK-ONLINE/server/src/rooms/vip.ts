import { createHmac, timingSafeEqual } from "node:crypto";

/**
 * A pass is issued by the VPN cabinet or bot to a subscriber:
 * base64url({"sub","exp","n"}).base64url(HMAC-SHA256). It works once.
 */
export interface VipPass { readonly subject: string; readonly expiresAt: number; readonly nonce: string; }

export function readVipPass(token: unknown, secret: string, now: number): VipPass | null {
  if (typeof token !== "string" || token.length > 512 || secret.length < 32) return null;
  const [body, signature, extra] = token.split(".");
  if (!body || !signature || extra !== undefined) return null;
  const expected = createHmac("sha256", secret).update(body).digest();
  const given = Buffer.from(signature, "base64url");
  if (given.length !== expected.length || !timingSafeEqual(given, expected)) return null;
  try {
    const { sub, exp, n } = JSON.parse(Buffer.from(body, "base64url").toString("utf8")) as Record<string, unknown>;
    if (typeof sub !== "string" || sub.length < 3 || sub.length > 80 || typeof n !== "string" || n.length < 8
      || n.length > 64 || typeof exp !== "number" || exp * 1000 <= now) return null;
    return { subject: sub, expiresAt: exp * 1000, nonce: n };
  } catch {
    return null;
  }
}

/** Until when (ms) the subscription is paid for; 0 if there is none. */
export type SubscriptionCheck = (subject: string) => Promise<number>;

export function httpSubscriptionCheck(url: string, secret: string): SubscriptionCheck {
  return async (subject) => {
    const target = new URL(url);
    target.searchParams.set("subject", subject);
    const response = await fetch(target, { headers: { "x-durak-secret": secret }, signal: AbortSignal.timeout(4_000) });
    if (!response.ok) throw new Error(`SUBSCRIPTION_CHECK_${response.status}`);
    const body = await response.json() as { until?: number };
    return Number(body.until ?? 0) * 1000;
  };
}
