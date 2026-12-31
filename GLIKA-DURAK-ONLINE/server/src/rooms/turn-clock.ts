/**
 * Server-owned turn deadlines.
 *
 * The scheduler is deliberately transport/database agnostic: production must
 * provide a durable repository (PostgreSQL) and invoke the game engine through
 * an authoritative, version-checked room command handler.
 */
export interface TurnDeadline {
  readonly roomId: string;
  readonly playerId: string;
  /** Monotonically increasing room state version when this turn began. */
  readonly stateVersion: number;
  /** Stable identifier makes replacement/cancellation race-safe. */
  readonly timeoutId: string;
  readonly deadlineAt: number;
  /** Lease expiry for a worker currently applying this timeout. */
  readonly leaseUntil?: number | null;
}

export interface TurnDeadlineRepository {
  /** Insert or replace the current deadline for this room. */
  save(deadline: TurnDeadline): Promise<void>;
  /** Remove only if timeoutId still identifies the current deadline. */
  remove(roomId: string, timeoutId: string): Promise<boolean>;
  /** Return durable deadlines, including ones whose deadlineAt is in the past. */
  listPending(): Promise<readonly TurnDeadline[]>;
  /**
   * Atomically acquire a short lease for a due deadline iff all identity
   * fields match and no unexpired lease exists. Keep the row until complete().
   */
  claimDue(deadline: TurnDeadline, now: number, leaseUntil: number): Promise<boolean>;
  /** Delete only after the timeout transition has been committed successfully. */
  complete(deadline: TurnDeadline): Promise<void>;
  /** Clear a worker lease so another attempt can retry immediately. */
  release(deadline: TurnDeadline): Promise<void>;
}

/** Handler must be idempotent by timeoutId; it should commit the room transition and its timeout event atomically. */
export type TimeoutHandler = (deadline: TurnDeadline) => Promise<void>;
type TimerHandle = ReturnType<typeof setTimeout>;

const MAX_TIMER_DELAY_MS = 2_147_000_000;
const CLAIM_LEASE_MS = 30_000;

function validateDeadline(deadline: TurnDeadline): void {
  if (!deadline.roomId || !deadline.playerId || !deadline.timeoutId) {
    throw new Error("Turn deadline identifiers must not be empty");
  }
  if (!Number.isSafeInteger(deadline.stateVersion) || deadline.stateVersion < 0) {
    throw new RangeError("stateVersion must be a non-negative safe integer");
  }
  if (!Number.isFinite(deadline.deadlineAt)) {
    throw new RangeError("deadlineAt must be a finite timestamp");
  }
}

/**
 * One scheduler instance per server process. Multiple instances are safe only
 * when the repository implements claimDue atomically across all processes.
 */
export class TurnClock {
  private readonly timers = new Map<string, TimerHandle>();
  private readonly current = new Map<string, TurnDeadline>();
  private stopped = false;

  constructor(
    private readonly repository: TurnDeadlineRepository,
    private readonly onTimeout: TimeoutHandler,
    private readonly now: () => number = Date.now,
  ) {}

  /** Persist first, then arm the in-process wake-up. */
  async start(deadline: TurnDeadline): Promise<void> {
    if (this.stopped) throw new Error("TurnClock has been stopped");
    validateDeadline(deadline);
    await this.repository.save(deadline);
    this.arm(deadline);
  }

  /**
   * Synchronize a deadline already committed atomically with a room transition.
   * This only arms the local wake-up; it does not write to the repository.
   */
  syncPersisted(roomId: string, deadline: TurnDeadline | null): void {
    if (this.stopped) return;
    if (deadline === null) {
      this.clearLocal(roomId);
      return;
    }
    if (deadline.roomId !== roomId) throw new Error("Deadline roomId does not match sync target");
    validateDeadline(deadline);
    this.arm(deadline);
  }

  /** Cancel is conditional, so a late cancellation cannot erase a newer turn. */
  async cancel(roomId: string, timeoutId: string): Promise<boolean> {
    this.clearLocal(roomId, timeoutId);
    return this.repository.remove(roomId, timeoutId);
  }

  /** Re-arm deadlines after process startup; expired deadlines fire immediately. */
  async restore(): Promise<number> {
    if (this.stopped) throw new Error("TurnClock has been stopped");
    const deadlines = await this.repository.listPending();
    for (const deadline of deadlines) {
      validateDeadline(deadline);
      this.arm(deadline);
    }
    return deadlines.length;
  }

  /** Stop local timers without deleting durable deadlines, for graceful shutdown. */
  stop(): void {
    this.stopped = true;
    for (const timer of this.timers.values()) clearTimeout(timer);
    this.timers.clear();
    this.current.clear();
  }

  private clearLocal(roomId: string, onlyTimeoutId?: string): void {
    const current = this.current.get(roomId);
    if (!current || (onlyTimeoutId && current.timeoutId !== onlyTimeoutId)) return;
    const timer = this.timers.get(roomId);
    if (timer) clearTimeout(timer);
    this.timers.delete(roomId);
    this.current.delete(roomId);
  }

  private arm(deadline: TurnDeadline, minimumDelayMs = 0): void {
    if (this.stopped) return;
    this.clearLocal(deadline.roomId);
    this.current.set(deadline.roomId, deadline);
    const wakeAt = Math.max(deadline.deadlineAt, deadline.leaseUntil ?? 0);
    const delay = Math.min(MAX_TIMER_DELAY_MS, Math.max(minimumDelayMs, wakeAt - this.now(), 0));
    const timer = setTimeout(() => {
      this.timers.delete(deadline.roomId);
      void this.fire(deadline);
    }, delay);
    this.timers.set(deadline.roomId, timer);
  }

  private async fire(deadline: TurnDeadline): Promise<void> {
    if (this.stopped || this.current.get(deadline.roomId)?.timeoutId !== deadline.timeoutId) return;
    const now = this.now();
    const wakeAt = Math.max(deadline.deadlineAt, deadline.leaseUntil ?? 0);
    if (wakeAt > now) {
      this.arm(deadline);
      return;
    }

    let claimed = false;
    try {
      const leaseUntil = now + CLAIM_LEASE_MS;
      claimed = await this.repository.claimDue(deadline, now, leaseUntil);
      if (!claimed) {
        const latest = (await this.repository.listPending()).find((entry) => entry.roomId === deadline.roomId);
        if (latest?.timeoutId === deadline.timeoutId) this.arm(latest);
        else this.clearLocal(deadline.roomId, deadline.timeoutId);
        return;
      }
      const claimedDeadline = { ...deadline, leaseUntil };
      await this.onTimeout(deadline);
      await this.repository.complete(claimedDeadline);
      // The handler may have re-armed this same turn (presence change); keep that timer.
      if (this.current.get(deadline.roomId) === deadline) this.clearLocal(deadline.roomId);
    } catch {
      if (claimed) await this.repository.release({ ...deadline, leaseUntil: now + CLAIM_LEASE_MS });
      this.arm(deadline, 1_000);
      // Avoid a tight retry loop; the durable deadline remains due.
    }
  }
}
