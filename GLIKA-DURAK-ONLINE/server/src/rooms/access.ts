import type { GameMode } from "../game/engine/types.js";

export type RoomVisibility = "public" | "vpn-members" | "password";

export interface VpnEntitlement {
  /** Set only after the VPN control plane has verified a signed entitlement. */
  readonly verified: boolean;
  readonly subjectId: string;
  readonly expiresAt: number;
}

export interface RoomAccessPolicy {
  readonly visibility: RoomVisibility;
  readonly mode: GameMode;
  readonly capacity: number;
  /** Store only a password hash; never store the numeric code itself. */
  readonly passwordHash?: string;
}

export interface JoinRequest {
  readonly userId: string;
  readonly now: number;
  readonly numericCode?: string;
  readonly vpnEntitlement?: VpnEntitlement;
}

export type JoinDecision =
  | { readonly allowed: true }
  | { readonly allowed: false; readonly reason: "AUTH_REQUIRED" | "VPN_REQUIRED" | "VPN_EXPIRED" | "PASSWORD_REQUIRED" | "PASSWORD_INVALID" | "ROOM_CONFIGURATION_INVALID" };

export type PasswordVerifier = (numericCode: string, passwordHash: string) => boolean;

const VPN_ONLY_MODES: readonly GameMode[] = ["transfer", "chinese"];

export function isVpnEntitlementActive(
  entitlement: VpnEntitlement | undefined,
  userId: string,
  now: number,
): boolean {
  return entitlement !== undefined
    && entitlement.verified
    && entitlement.subjectId === userId
    && Number.isFinite(entitlement.expiresAt)
    && entitlement.expiresAt > now;
}

/** Pure authorization policy. The caller must authenticate the user and verify VPN proof first. */
export function canJoinRoom(
  policy: RoomAccessPolicy,
  request: JoinRequest,
  verifyPassword: PasswordVerifier,
): JoinDecision {
  if (!request.userId) return { allowed: false, reason: "AUTH_REQUIRED" };
  if (policy.visibility === "public" && VPN_ONLY_MODES.includes(policy.mode)) {\n    return { allowed: false, reason: "ROOM_CONFIGURATION_INVALID" };\n  }\n  if (!Number.isInteger(policy.capacity) || policy.capacity < 2 || policy.capacity > 6) {
    return { allowed: false, reason: "ROOM_CONFIGURATION_INVALID" };
  }

  const needsVpn = policy.visibility === "vpn-members" || VPN_ONLY_MODES.includes(policy.mode);
  if (needsVpn) {
    const entitlement = request.vpnEntitlement;
    if (!entitlement || !entitlement.verified || entitlement.subjectId !== request.userId) {
      return { allowed: false, reason: "VPN_REQUIRED" };
    }
    if (entitlement.expiresAt <= request.now) {
      return { allowed: false, reason: "VPN_EXPIRED" };
    }
  }

  if (policy.visibility === "password") {
    if (!policy.passwordHash) return { allowed: false, reason: "ROOM_CONFIGURATION_INVALID" };
    if (!request.numericCode) return { allowed: false, reason: "PASSWORD_REQUIRED" };
    if (!/^\d{4,8}$/.test(request.numericCode)) {
      return { allowed: false, reason: "PASSWORD_INVALID" };
    }
    if (!verifyPassword(request.numericCode, policy.passwordHash)) {
      return { allowed: false, reason: "PASSWORD_INVALID" };
    }
  }

  if (policy.visibility !== "public" && policy.visibility !== "vpn-members" && policy.visibility !== "password") {
    return { allowed: false, reason: "ROOM_CONFIGURATION_INVALID" };
  }

  return { allowed: true };
}

export interface CreateRoomInput {
  readonly visibility: RoomVisibility;
  readonly mode: GameMode;
  readonly capacity: number;
  readonly passwordHash?: string;
}

export function validateRoomCreation(input: CreateRoomInput): void {
  if (!Number.isInteger(input.capacity) || input.capacity < 2 || input.capacity > 6) {
    throw new RangeError("Room capacity must be between 2 and 6 players");
  }
  if (input.visibility === "password" && !input.passwordHash) {
    throw new Error("A password hash is required for a password-protected room");
  }
  if (input.visibility !== "password" && input.passwordHash !== undefined) {
    throw new Error("A password hash is only valid for password-protected rooms");
  }
  if (input.visibility === "public" && VPN_ONLY_MODES.includes(input.mode)) {
    throw new Error("Transfer and Chinese Durak are available only to GLIKA VPN members");
  }
}
