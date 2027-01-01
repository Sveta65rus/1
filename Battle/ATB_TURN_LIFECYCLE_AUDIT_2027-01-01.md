# GLIKA: SUMMONERS — ATB and turn-lifecycle audit

Date: 2027-01-01  
Audited branch: `work/ui-responsive-increment13`  
Audited HEAD: `9ffbf005f1accf922c43c19cd2dfce8d8b3277c0`  
Scope: source/patch-chain review only. No Unity source was edited; no APK/player build was requested or run.

## Runtime sequence traced

The disposable-copy patch chain applies `ApplyAtbCombatSystem.py`, then `ApplyThreeSkills.py`, then `ApplyAutoBattle.py`. The latter inserts `TickAutoBattle` after the ATB tick. The base `BattlePrototype` supplies `AdvanceTurn`, `PlayerAction`, `EnemyTurn` and the existing status fields.

- `TickAtbGauge` advances living combatants by speed until the next readiness event. It freezes while a unit is active, an enemy action is pending, or the post-action delay has not elapsed.
- A ready unit is selected by gauge, then speed, then ally-side tie-break. `EndTurn` resets only the acting unit's gauge, clears the transient queue and lets the next ATB update select the next ready unit.
- Regular skill and Power Strike cooldowns decrement in `AdvanceTurn` when their owner becomes active. They are owner-turn based, not global-frame or global-round based.
- Burn damage and its remaining-turn counter are processed at the affected unit's turn start. Stun/Freeze counters are also consumed at that unit's turn start and cause that turn to be skipped. A burn that kills the unit is followed by the normal turn-end path.
- Boss ability cadence is counted per boss. The boss charges on the configured cadence check and resolves the warned attack on its next actual boss turn.
- Auto-battle routes actions through `PlayerAction`; its current priority is Power Strike, then a ready signature skill, then basic attack. A failed/no-op signature skill leaves the turn open so the next auto tick can fall back. The ×2 option changes `Time.timeScale` only during an active, unpaused battle and persists its setting.

These are source-level traces, not proof of in-game behavior.

## Validation status

GitHub Actions run #1358 (ID `53131963390`) on HEAD `9ffbf005f1accf922c43c19cd2dfce8d8b3277c0` completed successfully:
- Static project validation: SUCCESS.
- Unity 6.3 C# compile-only on a disposable project copy: SUCCESS.
- Windows player: SKIPPED.
- Unity PlayMode: SKIPPED.
- Android ARM64 APK: SKIPPED.

No APK/player was produced. The successful compile does not prove turn timing, status behavior, UI interaction or device rendering.

## Test gaps before treating combat as verified

The current `validate_combat_mechanics.py` checks source markers and runs a small independent Python ATB arithmetic simulation. It does not execute the generated C# state machine. The following need actual PlayMode coverage:

1. Two equal-speed units, faster-vs-slower units, and a nearly-ready slower unit; verify deterministic tie-breaks.
2. After an action, only the actor's gauge resets; dead units never receive another turn; empty-team victory/defeat is still detected.
3. Pause/resume freezes and resumes ATB without granting an extra turn. ×2 changes elapsed animation/AI timing but not the number of owner turns required by cooldowns.
4. Cooldown boundary tests for regular skills and Power Strike: use, count each subsequent owner turn, and assert the exact turn when the skill becomes available again.
5. Burn duration and damage ticks; burn killing a unit; Stun and Freeze each skipping exactly the intended affected-unit turn; define and test the case where both controls coexist.
6. Cleanse interaction with Burn/Stun/Freeze and status UI after expiration.
7. Boss telegraph, interruption/control policy, and execution on the next boss turn; verify cadence is independent of faster allies' turns.
8. Auto-battle consumes exactly one action per player turn, falls back after an unusable heal/shield skill, and stops on pause, battle end and no valid target.

## Decisions to preserve until tests

- Keep effect durations tied to affected-unit turns, not `Time.time` or `Time.timeScale`.
- Do not silently change cooldown semantics; test the current owner-turn decrement and then compare it with the approved design wording.
- Define whether simultaneous Stun + Freeze should consume both counters on one skipped turn or preserve one for a later turn.
- Keep the current boss warning/next-turn resolution explicit; do not merge it with generic control behavior without a test.

## Next ordered step

Add isolated PlayMode tests for the turn scheduler and status lifecycle once the Unity test runner is available. Until then, keep this audit as a test handoff and continue with non-overlapping work. Do not edit the ability/passive files reserved for PR #2 coordination. Keep `main`, the pinned baseline and `НЕ ТРОГАТЬ/GLIKA-SUMMONERS-UNITY/` read-only.
