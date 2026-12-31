import { afterEach, describe, expect, it, vi } from "vitest";
import { TurnClock, type TurnDeadline, type TurnDeadlineRepository } from "../../src/rooms/turn-clock.js";

class MemoryDeadlineRepository implements TurnDeadlineRepository {
  readonly pending = new Map<string, TurnDeadline>();
  readonly claims: string[] = [];
  async save(deadline: TurnDeadline): Promise<void> { this.pending.set(deadline.roomId, deadline); }
  async remove(roomId: string, timeoutId: string): Promise<boolean> {
    if (this.pending.get(roomId)?.timeoutId !== timeoutId) return false;
    this.pending.delete(roomId);
    return true;
  }
  async listPending(): Promise<readonly TurnDeadline[]> { return [...this.pending.values()]; }
  async claimDue(deadline: TurnDeadline, now: number, leaseUntil: number): Promise<boolean> {
    const current = this.pending.get(deadline.roomId);
    if (!current || current.timeoutId !== deadline.timeoutId || current.stateVersion !== deadline.stateVersion || current.deadlineAt > now || (current.leaseUntil ?? 0) > now) return false;
    this.pending.set(deadline.roomId, { ...current, leaseUntil });
    this.claims.push(deadline.timeoutId);
    return true;
  }
  async complete(deadline: TurnDeadline): Promise<void> {
    const current = this.pending.get(deadline.roomId);
    if (current?.timeoutId === deadline.timeoutId && current.stateVersion === deadline.stateVersion) this.pending.delete(deadline.roomId);
  }
  async release(deadline: TurnDeadline): Promise<void> {
    if (this.pending.get(deadline.roomId)?.timeoutId === deadline.timeoutId) this.pending.set(deadline.roomId, { ...deadline, leaseUntil: null });
  }
}

const makeDeadline = (overrides: Partial<TurnDeadline> = {}): TurnDeadline => ({
  roomId: "room-1",
  playerId: "player-a",
  stateVersion: 4,
  timeoutId: "timeout-4",
  deadlineAt: 5_000,
  ...overrides,
});

afterEach(() => vi.useRealTimers());

describe("TurnClock", () => {
  it("persists a deadline before firing its server-side timeout handler", async () => {
    vi.useFakeTimers();
    vi.setSystemTime(1_000);
    const repository = new MemoryDeadlineRepository();
    const handler = vi.fn(async () => undefined);
    const clock = new TurnClock(repository, handler, Date.now);

    await clock.start(makeDeadline());
    expect(repository.pending.get("room-1")?.timeoutId).toBe("timeout-4");
    await vi.advanceTimersByTimeAsync(3_999);
    expect(handler).not.toHaveBeenCalled();
    await vi.advanceTimersByTimeAsync(1);
    expect(handler).toHaveBeenCalledWith(makeDeadline());
    expect(repository.pending.size).toBe(0);
    clock.stop();
  });

  it("restores expired durable deadlines immediately after restart", async () => {
    vi.useFakeTimers();
    vi.setSystemTime(9_000);
    const repository = new MemoryDeadlineRepository();
    await repository.save(makeDeadline({ deadlineAt: 8_000 }));
    const handler = vi.fn(async () => undefined);
    const clock = new TurnClock(repository, handler, Date.now);

    expect(await clock.restore()).toBe(1);
    await vi.runOnlyPendingTimersAsync();
    expect(handler).toHaveBeenCalledTimes(1);
    clock.stop();
  });

  it("reclaims a timeout lease left behind by a crashed process", async () => {
    vi.useFakeTimers();
    vi.setSystemTime(5_000);
    const repository = new MemoryDeadlineRepository();
    await repository.save(makeDeadline({ leaseUntil: 6_000 }));
    const handler = vi.fn(async () => undefined);
    const clock = new TurnClock(repository, handler, Date.now);

    await clock.restore();
    await vi.advanceTimersByTimeAsync(999);
    expect(handler).not.toHaveBeenCalled();
    await vi.advanceTimersByTimeAsync(1);
    expect(handler).toHaveBeenCalledTimes(1);
    expect(repository.pending.size).toBe(0);
    clock.stop();
  });

  it("does not let a stale cancellation remove a newer deadline", async () => {
    const repository = new MemoryDeadlineRepository();
    const clock = new TurnClock(repository, async () => undefined);
    const first = makeDeadline();
    const second = makeDeadline({ stateVersion: 5, timeoutId: "timeout-5", deadlineAt: 6_000 });

    await clock.start(first);
    await clock.start(second);
    expect(await clock.cancel("room-1", first.timeoutId)).toBe(false);
    expect(repository.pending.get("room-1")?.timeoutId).toBe(second.timeoutId);
    clock.stop();
  });

  it("releases a claimed deadline when timeout processing fails", async () => {
    vi.useFakeTimers();
    vi.setSystemTime(5_000);
    const repository = new MemoryDeadlineRepository();
    const handler = vi.fn().mockRejectedValueOnce(new Error("temporary failure")).mockResolvedValue(undefined);
    const clock = new TurnClock(repository, handler, Date.now);
    await clock.start(makeDeadline());

    await vi.advanceTimersByTimeAsync(0);
    expect(repository.pending.get("room-1")?.timeoutId).toBe("timeout-4");
    expect(repository.pending.get("room-1")?.leaseUntil).toBeNull();
    expect(repository.claims).toEqual(["timeout-4"]);
    clock.stop();
  });

  it("rejects malformed deadlines", async () => {
    const clock = new TurnClock(new MemoryDeadlineRepository(), async () => undefined);
    await expect(clock.start(makeDeadline({ stateVersion: -1 }))).rejects.toThrow();
    clock.stop();
  });

  it("keeps the timer when the handler re-arms the same turn with a newer version", async () => {
    vi.useFakeTimers();
    vi.setSystemTime(1_000);
    const repository = new MemoryDeadlineRepository();
    const seen: number[] = [];
    const clock: TurnClock = new TurnClock(repository, async (deadline) => {
      seen.push(deadline.stateVersion);
      if (deadline.stateVersion !== 4) return;
      // A presence change committed first: same turn, newer room version.
      const moved = makeDeadline({ stateVersion: 5 });
      repository.pending.set(moved.roomId, moved);
      clock.syncPersisted(moved.roomId, moved);
    }, Date.now);

    await clock.start(makeDeadline());
    await vi.advanceTimersByTimeAsync(10_000);
    expect(seen).toEqual([4, 5]);
    clock.stop();
  });
});
