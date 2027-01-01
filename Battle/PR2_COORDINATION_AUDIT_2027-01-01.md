# PR #2 — coordination and overlap audit

Date: 2027-01-01  
Audited working branch: `work/ui-responsive-increment13` at `15effed4b1a09b86cabe5738a36062d3a87b8120`.

## Current PR state

- PR: https://github.com/Sveta65rus/1/pull/2
- Title: **Fix battle, active ability and passive integration**
- State: open, draft, not merged.
- PR head: `fix/battle-abilities-passives` at `f0b0396279f21ccea66ba3934a6508a74756f043`.
- PR base: `claude/review-fixes` at `ed424b3b042b74bf23eb592be6880966b0043be6`.
- The coordination request posted on the PR asks Claude to report current task, branch and touched paths before overlapping edits. No Claude reply/review was present in the retrieved PR timeline at this audit.

## Exact overlap with the next GLIKA effects increment

The PR changes shared ability/runtime files that the Hack + Rewrite implementation would need to extend:

- `GLIKA-SUMMONERS-PATCHES/Abilities/AbilityContract.cs`
- `GLIKA-SUMMONERS-PATCHES/Abilities/AbilityRuntime.cs`
- `GLIKA-SUMMONERS-PATCHES/Abilities/PassiveEventBus.cs`
- `GLIKA-SUMMONERS-PATCHES/ApplySummoningSystem.py`
- `GLIKA-SUMMONERS-PATCHES/validate_ability_system.py`
- `GLIKA-SUMMONERS-PATCHES/ApplyBattleAbilityPassiveIntegration.py`
- `GLIKA-SUMMONERS-PATCHES/validate_battle_ability_passives.py`
- `.github/workflows/glika-summoners-gameci.yml`

The PR also introduces passive effect application and a temporary attack-debuff path. That is not equivalent to GLIKA Hack (skill lock while preserving basic action) or Rewrite (explicit Defense-debuff / ally-stat-buff modes). Do not reinterpret those features as implementation of the signature effects.

## Verification on the audited working HEAD

GitHub Actions run #1356, ID `53129514809`, commit `15effed4b1a09b86cabe5738a36062d3a87b8120`:
- Static project validation: SUCCESS.
- Unity 6.3 C# compile-only on disposable project copy: SUCCESS.
- Windows x64 player: SKIPPED.
- Android ARM64 APK: SKIPPED.
- Unity PlayMode: SKIPPED.

No APK/player was built. Compile success applies to this exact audited HEAD, not to the unmerged PR head.

## Safe next action

Do not edit the overlapping files or merge PR #2 until Claude reports its ownership/status and the PR changes are reconciled against `work/ui-responsive-increment13`. Once coordinated, implement Hack and Rewrite on the agreed shared contract/runtime path, with explicit tests for skill-only lock, one enemy turn, boss policy, both Rewrite modes, modifier expiry, auto-battle and cooldown/turn behavior. Keep the protected Unity folder, baseline and all main branches unchanged.


## Deeper diff review — compatibility blockers

The full PR diff was inspected on 2027-01-01. It is not a narrow additive change and must not be merged wholesale into this branch:

1. `PassiveEventBus.cs` changes the execution interface from this branch's `CanTrigger(PassiveDefinition, owner, PassiveEvent)` and `TryApply(PassiveDefinition, owner, PassiveEvent)` to `IsRelevant(trigger, owner, source, target)` and `TryApply(passive, owner, eventTarget, magnitude)`. This is a direct source/API incompatibility with the current `ApplyPassiveBattleIntegration.py`, `PassiveRuntimePolicies.cs` and generated passive tests.
2. PR adds a second `ApplyBattleAbilityPassiveIntegration.py` architecture (legacy event target/magnitude, different passive context) while the current branch already has a catalog-backed integration using the full event object, owner policy helpers, deterministic RNG injection and death-event draining. Replacing it would discard or regress tested contracts unless reconciled explicitly.
3. PR also changes save schema/equipment ownership and collection service/UI, art orchestration, GameCI workflow, ability catalog migration and validators. These changes cross battle, progression and UI responsibilities and require per-file review, migration tests and workflow comparison; they are not safe as a blind merge.
4. PR changes the legacy chain migration's `maxTargets` and broadens chain semantics, plus introduces a fixed all-target limit of 8. These need focused regression tests against the current 5-unit team rule and existing chain data.
5. PR base is `claude/review-fixes`, not the current `work/ui-responsive-increment13` branch. Its patch therefore cannot be assumed to apply cleanly or preserve all work on the canonical working branch.

Conclusion: keep PR #2 open and unmerged. Wait for Claude's status/ownership response; then cherry-pick or port only reviewed, compatible hunks into the canonical branch, with separate validation for save migration, equipment instance uniqueness, battle target resolution and passive event semantics. No code from PR #2 was copied into this branch during this audit.
