# GLIKA: SUMMONERS — Passive runtime integration audit

Date: 2027-01-01
Scope: read-only audit before wiring passive definitions into the battle loop.

## Findings

1. `Abilities/PassiveEventBus.cs` defines the trigger enum, registration de-duplication, per-owner runtime state, chance, cooldown and activation-cap handling. It is currently a contract only: no battle lifecycle publisher is connected.
2. `migrate_ability_catalog.py` preserves an optional `passives` array while migrating the legacy v1 creature catalog to v2. The current source catalog has no authored passive definitions.
3. `validate_ability_system.py` currently requires every migrated creature to have `passives == []`. That assertion must be replaced with schema and per-definition validation before real passives can be authored.
4. `ApplyAbilitySystem.py` copies the ability/passive contract files and generates `GLIKA_AbilityCatalog.v2.json`, but no runtime catalog loader or battle registration/publishing path currently consumes passive definitions.
5. `ApplySummoningSystem.py` generates the battle adapter for active signature skills and retains each creature's `CreatureDefinition`; it does not register passive state or publish passive triggers.
6. Existing active signature skills and the legacy `signatureSkill` compatibility field must remain unchanged during passive integration.

## Required implementation sequence

1. Extend catalog validation to accept zero or more valid passive records without requiring them to be empty; retain strict validation for IDs, trigger, effect, target, chance, duration, cooldown and activation cap.
2. Add a runtime catalog loader for the generated v2 resource and prove that the loaded passive definitions map to the owning creature IDs.
3. Register each battle combatant's passives exactly once per battle, reset event-bus state on battle rebuild, and keep passive runtime state battle-local.
4. Publish lifecycle events at well-defined points: BattleStart, TurnStart, BeforeAttack, AfterAttack, BeforeDamage, AfterDamage, AfterHeal, AllyDeath, EnemyDeath and TurnEnd. Avoid double-publishing nested damage/death paths.
5. Implement an explicit passive execution adapter with bounded supported target/effect combinations; reject unsupported combinations rather than silently applying a different effect.
6. Add static tests for catalog loading, registration uniqueness, event ordering, cooldown/activation caps, and no effect on existing campaign saves/reward transactions.
7. Run static validation and Unity C# compile CI. PlayMode and device tests remain separate requirements.

## Scope boundary

This commit records findings only. It does not invent passive balance/design for the 30 existing creatures, does not alter campaign data or active skills, and does not change the protected Unity source. Runtime integration is the next code increment.
