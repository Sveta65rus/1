import { describe, expect, it, vi } from "vitest";
import { canJoinRoom, validateRoomCreation, type RoomAccessPolicy, type VpnEntitlement } from "../../src/rooms/access.js";

const activeVpn: VpnEntitlement = {
  verified: true,
  subjectId: "vpn-user",
  expiresAt: 2_000,
};
const verify = (code: string, hash: string) => code === "1234" && hash === "stored-hash";

describe("room access", () => {
  it("allows anyone authenticated into a public throw-in room", () => {
    const policy: RoomAccessPolicy = { visibility: "public", mode: "throw-in", capacity: 6 };
    expect(canJoinRoom(policy, { userId: "guest", now: 1_000 }, verify)).toEqual({ allowed: true });
  });

  it("requires a verified active GLIKA VPN entitlement for VPN rooms", () => {
    const policy: RoomAccessPolicy = { visibility: "vpn-members", mode: "throw-in", capacity: 4 };
    expect(canJoinRoom(policy, { userId: "vpn-user", now: 1_000, vpnEntitlement: activeVpn }, verify))
      .toEqual({ allowed: true });
    expect(canJoinRoom(policy, { userId: "guest", now: 1_000 }, verify))
      .toEqual({ allowed: false, reason: "VPN_REQUIRED" });
  });

  it("gates transfer and Chinese Durak even in password rooms", () => {
    const transfer: RoomAccessPolicy = {
      visibility: "password", mode: "transfer", capacity: 4, passwordHash: "stored-hash",
    };
    expect(canJoinRoom(transfer, {
      userId: "guest", now: 1_000, numericCode: "1234",
    }, verify)).toEqual({ allowed: false, reason: "VPN_REQUIRED" });
    expect(canJoinRoom({ ...transfer, mode: "chinese" }, {
      userId: "vpn-user", now: 1_000, numericCode: "1234", vpnEntitlement: activeVpn,
    }, verify)).toEqual({ allowed: true });
  });

  it("rejects expired or mismatched VPN entitlements", () => {
    const policy: RoomAccessPolicy = { visibility: "vpn-members", mode: "throw-in", capacity: 2 };
    expect(canJoinRoom(policy, {
      userId: "vpn-user", now: 2_000,
      vpnEntitlement: { ...activeVpn, expiresAt: 2_000 },
    }, verify)).toEqual({ allowed: false, reason: "VPN_EXPIRED" });
    expect(canJoinRoom(policy, {
      userId: "someone-else", now: 1_000, vpnEntitlement: activeVpn,
    }, verify)).toEqual({ allowed: false, reason: "VPN_REQUIRED" });
  });

  it("checks numeric room codes without persisting plaintext codes", () => {
    const policy: RoomAccessPolicy = {
      visibility: "password", mode: "throw-in", capacity: 4, passwordHash: "stored-hash",
    };
    expect(canJoinRoom(policy, { userId: "guest", now: 1_000 }, verify))
      .toEqual({ allowed: false, reason: "PASSWORD_REQUIRED" });
    expect(canJoinRoom(policy, { userId: "guest", now: 1_000, numericCode: "12" }, verify))
      .toEqual({ allowed: false, reason: "PASSWORD_INVALID" });
    expect(canJoinRoom(policy, { userId: "guest", now: 1_000, numericCode: "9999" }, verify))
      .toEqual({ allowed: false, reason: "PASSWORD_INVALID" });
    expect(canJoinRoom(policy, { userId: "guest", now: 1_000, numericCode: "1234" }, verify))
      .toEqual({ allowed: true });
  });

  it("rejects public rooms configured with VPN-only game modes", () => {
    expect(() => validateRoomCreation({
      visibility: "public", mode: "transfer", capacity: 4,
    })).toThrow();
    expect(() => validateRoomCreation({
      visibility: "password", mode: "throw-in", capacity: 4, passwordHash: "hash",
    })).not.toThrow();
    expect(() => validateRoomCreation({
      visibility: "password", mode: "throw-in", capacity: 7, passwordHash: "hash",
    })).toThrow();
  });
});
