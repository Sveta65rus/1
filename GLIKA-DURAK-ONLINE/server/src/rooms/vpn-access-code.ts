import { createHmac, randomInt, timingSafeEqual } from "node:crypto";

export interface AuthenticatedVpnAccount {
  readonly userId: string;
  /** Must be derived from the authenticated VPN cabinet session, never request JSON. */
}

export interface VpnSubscriptionStatus {
  readonly userId: string;
  readonly status: "active" | "inactive" | "expired" | "suspended";
  readonly validUntil: number;
}

export interface VpnSubscriptionProvider {
  getSubscriptionStatus(userId: string): Promise<VpnSubscriptionStatus>;
}

export interface AccessCodeRecord {
  readonly codeDigest: string;
  readonly vpnUserId: string;
  readonly purpose: "durak-vpn-group";
  readonly expiresAt: number;
  readonly consumedAt: number | null;
}

export interface AccessCodeRepository {
  /** Must enforce uniqueness of codeDigest and atomically insert the record. */
  insert(record: AccessCodeRecord): Promise<void>;
  /** Atomically mark consumed, but return the pre-consumption record snapshot; return null if already used/expired. */
  consume(codeDigest: string, purpose: "durak-vpn-group", now: number): Promise<AccessCodeRecord | null>;
}

export interface IssueCodeResult {
  readonly code: string;
  readonly expiresAt: number;
  readonly purpose: "durak-vpn-group";
}

export class VpnAccessRequiredError extends Error {
  constructor() {
    super("An active GLIKA VPN subscription is required");
    this.name = "VpnAccessRequiredError";
  }
}

export class DurakCodeInvalidError extends Error {
  constructor() {
    super("The Durak access code is invalid, expired or already used");
    this.name = "DurakCodeInvalidError";
  }
}

const CODE_TTL_MS = 10 * 60 * 1000;
const CODE_DIGITS = 8;

function createNumericCode(): string {
  return randomInt(0, 10 ** CODE_DIGITS).toString().padStart(CODE_DIGITS, "0");
}

function digestCode(code: string, pepper: string): string {
  return createHmac("sha256", pepper).update("durak-vpn-group:").update(code).digest("hex");
}

port { createHmac, randomInt, timingSafeEqual } from "node:crypto";

export interface AuthenticatedVpnAccount {
  readonly userId: string;
  /** Must be derived from the authenticated VPN cabinet session, never request JSON. */
}

export interface VpnSubscriptionStatus {
  readonly userId: string;
  readonly status: "active" | "inactive" | "expired" | "suspended";
  readonly validUntil: number;
}

export interface VpnSubscriptionProvider {
  getSubscriptionStatus(userId: string): Promise<VpnSubscriptionStatus>;
}

export interface AccessCodeRecord {
  readonly codeDigest: string;
  readonly vpnUserId: string;
  readonly purpose: "durak-vpn-group";
  readonly expiresAt: number;
  readonly consumedAt: number | null;
}

export interface AccessCodeRepository {
  /** Must enforce uniqueness of codeDigest and atomically insert the record. */
  insert(record: AccessCodeRecord): Promise<void>;
  /** Atomically mark consumed, but return the pre-consumption record snapshot; return null if already used/expired. */
  consume(codeDigest: string, purpose: "durak-vpn-group", now: number): Promise<AccessCodeRecord | null>;
}

export interface IssueCodeResult {
  readonly code: string;
  readonly expiresAt: number;
  readonly purpose: "durak-vpn-group";
}

export class VpnAccessRequiredError extends Error {
  constructor() {
    super("An active GLIKA VPN subscription is required");
    this.name = "VpnAccessRequiredError";
  }
}

export class DurakCodeInvalidError extends Error {
  constructor() {
    super("The Durak access code is invalid, expired or already used");
    this.name = "DurakCodeInvalidError";
  }
}

const CODE_TTL_MS = 10 * 60 * 1000;
const CODE_DIGITS = 8;

function createNumericCode(): string {
  return randomInt(0, 10 ** CODE_DIGITS).toString().padStart(CODE_DIGITS, "0");
}

function digestCode(code: string, pepper: string): string {
  return createHmac("sha256", pepper).update("durak-vpn-group:").update(code).digest("hex");
}

function equalDigest(a: string, b: string): boolean {
  const left = Buffer.from(a, "hex");
  const right = Buffer.from(b, "hex");
  return left.length === right.length && timingSafeEqual(left, right);
}

/**
 * Called by the authenticated GLIKA VPN cabinet backend.
 * The caller supplies the user ID from its verified session, not from a browser form.
 */
export async function issueDurakGroupCode(
  account: AuthenticatedVpnAccount,
  subscriptions: VpnSubscriptionProvider,
  repository: AccessCodeRepository,
  pepper: string,
  now = Date.now(),
): Promise<IssueCodeResult> {
  if (!account.userId || pepper.length < 32) {
    throw new Error("Invalid authenticated account or server code secret");
  }
  const subscription = await subscriptions.getSubscriptionStatus(account.userId);
  if (
    subscription.userId !== account.userId
    || subscription.status !== "active"
    || !Number.isFinite(subscription.validUntil)
    || subscription.validUntil <= now
  ) {
    throw new VpnAccessRequiredError();
  }

  const expiresAt = Math.min(now + CODE_TTL_MS, subscription.validUntil);
  // A collision is extraordinarily unlikely, but storage uniqueness is still mandatory.
  for (let attempt = 0; attempt < 3; attempt += 1) {
    const code = createNumericCode();
    const codeDigest = digestCode(code, pepper);
    try {
      await repository.insert({
        codeDigest,
        vpnUserId: account.userId,
        purpose: "durak-vpn-group",
        expiresAt,
        consumedAt: null,
      });
      return { code, expiresAt, purpose: "durak-vpn-group" };
    } catch (error) {
      if (attempt === 2) throw error;
    }
  }
  throw new Error("Unable to issue a unique Durak access code");
}

/** Redeems a cabinet-issued code once and returns the VPN account it belongs to. */
export async function redeemDurakGroupCode(
  code: string,
  repository: AccessCodeRepository,
  pepper: string,
  now = Date.now(),
): Promise<{ readonly vpnUserId: string; readonly group: "vpn-members" }> {
  if (!/^\d{8}$/.test(code) || pepper.length < 32) {
    throw new DurakCodeInvalidError();
  }
  const record = await repository.consume(digestCode(code, pepper), "durak-vpn-group", now);
  if (!record || record.purpose !== "durak-vpn-group" || record.expiresAt <= now || record.consumedAt !== null) {
    throw new DurakCodeInvalidError();
  }
  return { vpnUserId: record.vpnUserId, group: "vpn-members" };
}

/** Re-check entitlement on every protected join; redemption alone is not permanent access. */
export async function assertActiveVpnMember(
  userId: string,
  subscriptions: VpnSubscriptionProvider,
  now = Date.now(),
): Promise<void> {
  const subscription = await subscriptions.getSubscriptionStatus(userId);
  if (
    subscription.userId !== userId
    || subscription.status !== "active"
    || subscription.validUntil <= now
  ) {
    throw new VpnAccessRequiredError();
  }
}
