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
