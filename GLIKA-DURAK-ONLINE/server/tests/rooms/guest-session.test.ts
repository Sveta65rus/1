import { describe, expect, it } from "vitest";
import { authenticateGuestRequest, issueGuestSession, verifyGuestToken } from "../../src/rooms/guest-session.js";

const secret = "test-only-secret-that-is-long-enough-32";

describe("public guest sessions", () => {
  it("issues a server-generated identity and verifies it until expiry", () => {
    const session = issueGuestSession(secret, { now: 1_000_000, ttlMs: 120_000 });
    expect(session.userId).toMatch(/^guest_[0-9a-f-]{36}$/i);
    expect(verifyGuestToken(session.token, secret, 1_000_001)).toEqual({ userId: session.userId });
    expect(verifyGuestToken(session.token, secret, session.expiresAt)).toBeNull();
  });

  it("rejects tampered tokens and a different signing secret", () => {
    const session = issueGuestSession(secret, { now: 1_000_000 });
    expect(verifyGuestToken(session.token + "x", secret, 1_000_001)).toBeNull();
    expect(verifyGuestToken(session.token, secret + "-wrong", 1_000_001)).toBeNull();
  });

  it("rejects invalid secrets and out-of-policy lifetimes", () => {
    expect(() => issueGuestSession("short")).toThrow();
    expect(() => issueGuestSession(secret, { ttlMs: 60_000 * 61 })).toThrow();
    expect(verifyGuestToken("invalid", "short")).toBeNull();
  });

  it("authenticates only the dedicated WebSocket path and token parameter", () => {
    const session = issueGuestSession(secret, { now: 1_000_000 });
    const request = (url: string) => ({ url }) as import("node:http").IncomingMessage;
    expect(authenticateGuestRequest(request(`/ws?token=${encodeURIComponent(session.token)}`), secret, 1_000_001))
      .toEqual({ userId: session.userId });
    expect(authenticateGuestRequest(request(`/health?token=${encodeURIComponent(session.token)}`), secret, 1_000_001))
      .toBeNull();
  });
});
