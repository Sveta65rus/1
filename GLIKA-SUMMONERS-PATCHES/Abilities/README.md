# GLIKA: SUMMONERS — ability system contract

This folder contains source templates copied only into the disposable Unity project by
`ApplyAbilitySystem.py`. The protected project under `НЕ ТРОГАТЬ/` is never edited.

## Stage 1 — data contract

- `AbilityDefinition`: stable ID, localized display strings, active/passive kind,
  effect, target rule, resource and cost, cooldown, duration, power, target count and chain settings.
- `PassiveDefinition`: stable ID, trigger, effect, target rule, chance, duration,
  internal cooldown and activation cap.
- Legacy `signatureSkill` records are migrated to one active ability without changing
  their IDs or the source catalog.

## Stage 2 — executor

`AbilityExecutor.TryExecute` centralizes active ability validation, cooldown, resource
checks, target resolution, effect dispatch and activation bookkeeping. Game-specific
effect application and target selection are supplied by `IAbilityExecutionContext`.

The context owns resource accounting through `TryReserve`, `CommitReservation` and
`CancelReservation`. It must not deduct a resource before reservation succeeds, must
release a reservation when no target effect is applied, and must commit only after at
least one target effect succeeds. The battle adapter must define whether partial
multi-target success is allowed and test that policy.

## Stage 3 — passives

`PassiveEventBus` dispatches explicit battle triggers. Registrations are de-duplicated by owner object identity plus passive ID (not by a
potentially colliding object hash), runtime state IDs must match their definitions,
iteration uses a snapshot, and per-passive cooldown/activation caps are tracked.
The battle layer must publish events at the documented points; unregistered or
unpublished triggers do not fire.

## Stage 4 — integration

The generated runtime is installed in the disposable Unity copy. Existing
`signatureSkill` remains the compatibility source of truth for the current 30
creatures. New multi-ability and passive catalog entries are not enabled until the
battle adapter maps every effect and target rule and the corresponding tests pass.

## Stage 5 — verification

Run `python GLIKA-SUMMONERS-PATCHES/validate_ability_system.py`, then the
existing static validation and Unity C# compile workflow. A successful compile is
not a substitute for PlayMode or physical-device testing.

## Integration boundary (current increment)

The generated `BattlePrototype` now routes catalog-backed legacy signature skills
through `AbilityExecutor` using a battle-local adapter. The adapter supports the
existing single-target rules `EnemySingle`, `AllyLowestHpRatio` and `SelfOrAlly`,
uses no resource cost (Mana/Energy remain unavailable), and dispatches the effect,
power, secondary power, duration and chain parameters directly to the battle adapter.
The adapter applies supported effects without calling the legacy catalog effect handler.
`AbilityRuntimeState` is the sole cooldown counter for catalog abilities; the legacy
integer cooldown remains only for the ScriptableObject fallback. ScriptableObject-only starter skills retain the
legacy `ExecuteSignatureSkill` fallback.

This is a compatibility bridge, not yet a full multi-ability battle system. Passive
definitions are not yet registered or published by the battle loop; multi-active
selection, Mana/Energy UI, area targeting and live passive effects remain disabled.
Static checks and Unity C# compile must pass before this integration is considered
verified; PlayMode and physical-device tests are still required.
