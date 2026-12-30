import { describe, expect, it } from "vitest";
import {
  assertActiveVpnMember,
  DurakCodeInvalidError,
  issueDurakGroupCode,
  redeemDurakGroupCode,
  VpnAccessRequiredError,
  type AccessCodeRecord,
  type AccessCodeRepository,
  type VpnSubscriptionProvider,
} from "../../src/rooms/vpn-access-code.js";

class MemoryCodeRepository implements AccessCodeRepository {
  readonly records = new Map<string, AccessCodeRecord>();

  async insert(record: AccessCodeRecord): Promise<void> {
    if (this.records.has(record.codeDigest)) throw new Error("duplicate digest");
    this.records.set(record.codeDigest, record);
  }

  async consume(digest: string, purpose: "durak-vpn-group", now: number): Promise<AccessCodeRecord | null> {
    const record = this.records.get(digest);
    if (!record || record.purpose !== purpose || record.expiresAt <= now || record.consumedAt !== null) {
      return null;
    }
    const consumed = { ...record, consumedAt: now };
    this.records.set(digest, consumed);
    return consumed;
  }
}

const activeProvider: VpnSubscriptionProvider = {
  async getSubscriptionStatus(userId) {
    return { userId, status: "active", validUntil: 50_000 };
  },
};

describe("GLIKA VPN Durak access codes", () => {
  it("issues a short-lived numeric code only to an active authenticated VPN account", async () => {
    const repository = new MemoryCodeRepository();
    const issued = await issueDurakGroupCode(
      { userId: "vpn-account-1" }, activeProvider, repository, "a-secure-server-pepper-of-at-least-32-chars", 1_000,
    );
    expect(issued.code).toMatch(/^\d{8}$/);
    expect(issued.expiresAt).toBe(11_000);
    expect([...repository.records.values()][0]?.vpnUserId).toBe("vpn-account-1");
    expect([...repository.records.values()][0]).not.toHaveProperty("code");
  });

  it("does not issue a code for inactive VPN accounts", async () => {
    const repository = new MemoryCodeRepository();
    const inactive: VpnSubscriptionProvider = {
      async getSubscriptionStatus(userId) {
        return { userId, status: "expired", validUntil: 500 };
      },
    };
    await expect(issueDurakGroupCode(
      { userId: "vpn-account-2" }, inactive, repository, "a-secure-server-pepper-of-at-least-32-chars", 1_000,
    )).rejects.toBeInstanceOf(VpnAccessRequiredError);
    expect(repository.records.size).toBe(0);
  });

  it("redeems the code once and binds the game identity to the VPN account", async () => {
    const repository = new MemoryCodeRepository();
    const issued = await issueDurakGroupCode(
      { userId: "vpn-account-3" }, activeProvider, repository, "a-secure-server-pepper-of-at-least-32-chars", 1_000,
    );
    const redeemed = await redeemDurakGroupCode(
      issued.code, repository, "a-secure-server-pepper-of-at-least-32-chars", 2_000,
    );
    expect(redeemed).toEqual({ vpnUserId: "vpn-account-3", group: "vpn-members" });
    await expect(redeemDurakGroupCode(
      issued.code, repository, "a-secure-server-pepper-of-at-least-32-chars", 2_001,
    )).rejects.toBeInstanceOf(DurakCodeInvalidError);
  });

  it("rejects malformed, expired and wrong-secret codes", async () => {
    const repository = new MemoryCodeRepository();
    await expect(redeemDurakGroupCode("123", repository, "a-secure-server-pepper-of-at-least-32-chars"))
      .rejects.toBeInstanceOf(DurakCodeInvalidError);
    const issued = await issueDurakGroupCode(
      { userId: "vpn-account-4" }, activeProvider, repository, "a-secure-server-pepper-of-at-least-32-chars", 1_000,
    );
    await expect(redeemDurakGroupCode(
      issued.code, repository, "another-secure-server-pepper-of-at-least-32-chars", 2_000,
    )).rejects.toBeInstanceOf(DurakCodeInvalidError);
    await expect(redeemDurakGroupCode(
      issued.code, repository, "a-secure-server-pepper-of-at-least-32-chars", issued.expiresAt,
    )).rejects.toBeInstanceOf(DurakCodeInvalidError);
  });

  it("rechecks the VPN subscription for subsequent protected access", async () => {
    const inactive: VpnSubscriptionProvider = {
      async getSubscriptionStatus(userId) {
        return { userId, status: "suspended", validUntil: 50_000 };
      },
    };
    await expect(assertActiveVpnMember("vpn-account-5", inactive, 1_000))
      .rejects.toBeInstanceOf(VpnAccessRequiredError);
  });
});
