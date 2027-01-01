# GLIKA: SUMMONERS — AbilityDefinition and passive integration handoff

Date: 2027-01-01
Scope: repository patch implementation and CI compile verification. No protected source edits.

## Current implementation

- The existing 30-creature catalog migrates to schema v2 with one active ability per legacy signature skill. The source catalog is preserved, and all `passives[]` entries are carried forward.
- `PassiveDefinition.TryCreateFromCatalog` safely converts named enum values and rejects unsupported effect/target combinations.
- `ApplyPassiveBattleIntegration.py` is applied after `ApplyAutoBattle.py` to the disposable Unity copy.
- Runtime loads `GLIKA_AbilityCatalog.v2`, registers configured passives by creature ID and resets the event bus for each new/replayed stage.
- All ten events are wired: BattleStart, TurnStart, BeforeAttack, AfterAttack, BeforeDamage, AfterDamage, AfterHeal, AllyDeath, EnemyDeath and TurnEnd.
- Passive state tracks internal cooldown and activation cap. Death triggers are deduplicated. Nested passive-trigger dispatch is suppressed to avoid recursion; deaths caused by passive effects are processed after the current event.
- The battle effect adapter supports single-target Damage, Heal, Shield, BuffAttack, ApplyBurn, Freeze, Stun and Cleanse. The complete event is passed into the adapter, allowing defensive damage passives to target the actual attacker. Unsupported DebuffAttack, Summon and area-target rules fail closed.
- The adapter now resolves team-relative effects for both player and enemy owners.

## Important limits

- All 30 current creature records have empty `passives[]` arrays. The runtime can load/register configured passive entries, but no passive effect is active in the shipped draft catalog.
- Passive event wiring is source-level and CI-compile verified only after the new run completes. No PlayMode/device validation has been claimed.
- Passive event publishing is non-reentrant: effects caused by a passive do not recursively emit attack/damage/heal events, but newly caused deaths are still drained and dispatched once.
- No changes were made to campaign rewards, save schema, creature stats or passive roster balance.
- The source Unity project in `НЕ ТРОГАТЬ/` remains read-only. Changes are made by Python patch in the disposable CI copy. No APK/player build is requested.

## Next checks

1. Run static validator and Unity C# compile on the passive integration.
2. Add focused PlayMode tests for catalog parse, registration, chance/cooldown caps, team-relative targeting, all ten triggers and death deduplication.
3. Only after tests, design a small authored passive set with explicit balance and migration tests.


## Verification record — 2027-01-01

- GitHub Actions #1318: static project validation PASS; Unity 6.3 C# compile PASS on the disposable project copy. Player/Android build and PlayMode were skipped; no APK/player generated.
- GitLab mirror pipelines: Battle 3270736277 PASS; Progression 3270736335 PASS; UI 3270736490 PASS.
- All ten passive lifecycle events are wired and filtered by participating owner. Damage/heal target resolution receives the complete event context; passive-generated event recursion is blocked and deaths are processed once.
- This confirms patch application, source validation and compilation only. Runtime behaviour in PlayMode or on a physical device is not yet verified.
- Current catalog remains 30 creatures with empty passive arrays; no actual passive has been enabled or balanced.


## Passive PlayMode test suite prepared — 2027-01-01

- Extracted owner/trigger eligibility, target selection and once-per-battle death tracking into pure policy helpers used by the battle adapter.
- Added deterministic random-source injection to PassiveEventBus so chance checks can be tested without flaky probabilistic assertions.
- Added PlayMode tests for the ten triggers, event-owner filtering, duplicate registrations, cooldowns, chance, activation caps, target fallback rules, death de-duplication and fail-closed catalog entries.
- Tests are generated in the disposable Unity copy and compiled by the Unity C# compile workflow. The PlayMode job remains gated by `UNITY_HEADLESS_CI=true`; no PlayMode execution is claimed.
