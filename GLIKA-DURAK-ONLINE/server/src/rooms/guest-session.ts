import { createHmac, randomUUID, timingSafeEqual } from "node:crypto";
import type { IncomingMessage } from "node:http";

export interface GuestPrincipal {
  readonly userId: string;
}

export interface GuestSession {
  readonly token: string;
  readonly userId: string;
  readonly expiresAt: number;
}

interface GuestTokenPayload {
  readonly sub: string;
  readonly exp: number;
  readonly iss: "glika-durak-guest";
  readonly ver: 1;
}

const DEFAULT_TTL_MS = 15 * 60 * 1000;
const MAX_TTL_MS = 60 * 60 * 1000;

function sign(encodedPayload: string, secret: string): Buffer {
  return createHmac("sha256", secret).update(encodedPayload).digest();
}

function encodePayload(payload: GuestTokenPayload): string {
  return Buffer.from(JSON.stringify(payload), "utf8").toString("base64url");
}

/**
 * Issues a short-lived anonymous identity. The browser never chooses its own
 * userId; it is generated here and cryptographically bound to the token.
 */
export function issueGuestSession(
  secret: string,
  options: { readonly now?: number; readonly ttlMs?: number; readonly userId?: string } = {},
): GuestSession {
  if (secret.length < 32) throw new Error("DURAK_GUEST_TOKEN_SECRET must contain at least 32 characters");
  const now = options.now ?? Date.now();
  const ttlMs = options.ttlMs ?? DEFAULT_TTL_MS;
  if (!Number.isSafeInteger(now) || !Number.isSafeInteger(ttlMs) || ttlMs < 60_000 || ttlMs > MAX_TTL_MS) {
    throw new RangeError("Guest session time or TTL is invalid");
  }
  const userId = options.userId ?? `guest_${randomUUID()}`;
  const expiresAt = now + ttlMs;
  const payload: GuestTokenPayload = { sub: userId, exp: expiresAt, iss: "glika-durak-guest", ver: 1 };
  const encoded = encodePayload(payload);
  const token = `${encoded}.${sign(encoded, secret).toString("base64url")}`;
  return { token, userId, expiresAt };
}

/** Verify only a server-signed, unexpired guest token. */
export function verifyGuestToken(
  token: string,
  secret: string,
  now = Date.now(),
): GuestPrincipal | null {
  if (secret.length < 32 || token.length > 2048 || !Number.isSafeInteger(now)) return null;
  const separator = token.indexOf(".");
  if (separator <= 0 || separator !== token.lastIndexOf(".")) return null;
  const encoded = token.slice(0, separator);
  const suppliedSignature = token.slice(separator + 1);
  let actualSignature: Buffer;
  try {
    actualSignature = Buffer.from(suppliedSignature, "base64url");
  } catch {
    return null;
  }
  const expectedSignature = sign(encoded, secret);
  if (actualSignature.length !== expectedSignature.length
    || !timingSafeEqual(actualSignature, expectedSignature)) return null;

  try {
    const payload = JSON.parse(Buffer.from(encoded, "base64url").toString("utf8")) as Partial<GuestTokenPayload>;
    if (
      payload.iss !== "glika-durak-guest"
      || payload.ver !== 1
      || typeof payload.sub !== "string"
      || !/^guest_[0-9a-f-]{36}$/i.test(payload.sub)
      || typeof payload.exp !== "number"
      || !Number.isSafeInteger(payload.exp)
      || payload.exp <= now
      || payload.exp > now + MAX_TTL_MS
    ) return null;
    return { userId: payload.sub };
  } catch {
    return null;
  }
}

/**
 * Browser WebSocket clients cannot set Authorization headers. Until the
 * gateway supports a cookie/subprotocol handshake, the short-lived token is
 * accepted only from the dedicated token query parameter. Reverse-proxy access
 * logs must redact query strings for /ws.
 */
export function authenticateGuestRequest(
  request: IncomingMessage,
  secret: string,
  now = Date.now(),
): GuestPrincipal | null {
  let url: URL;
  try {
    url = new URL(request.url ?? "/", "http://localhost");
  } catch {
    return null;
  }
  if (url.pathname !== "/ws") return null;
  const token = url.searchParams.get("token");
  if (!token) return null;
  return verifyGuestToken(token, secret, now);
}


/** Verify a guest bearer token on authenticated HTTP endpoints. */
export function authenticateGuestBearerRequest(
  request: IncomingMessage,
  secret: string,
  now = Date.now(),
): GuestPrincipal | null {
  const authorization = request.headers.authorization;
  if (!authorization || !authorization.startsWith("Bearer ")) return null;
  return verifyGuestToken(authorization.slice(7), secret, now);
}
