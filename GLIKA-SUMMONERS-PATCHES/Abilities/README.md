# GLIKA: SUMMONERS — ability and passive system contract

This folder contains source templates copied only into the disposable Unity project by
`ApplyAbilitySystem.py`. The protected project under `НЕ ТРОГАТЬ/` is never edited.

## Stage 1 — data contract

- `AbilityDefinition`: stable ID, localized display strings, active/passive kind,
  effect, target rule, resource and cost, cooldown, duration, power, target count and chain settings.
- `PassiveDefinition`: stable ID, trigger, effect, target rule, chance, duration,
  internal cooldown and activation cap.
- Legacy `signatureSkill` records are migrated to one active ability without changing
  their IDs or the source catalog. The migration preserves each creature's `passives[]` array.

## Stage 2 — active executor

`AbilityExecutor.TryExecute` centralizes active ability validation, cooldown, resource
checks, target resolution, effect dispatch and activation bookkeeping. Game-specific
effect application and target selection are supplied by `IAbilityExecutionContext`.

The context owns resource accounting through `TryReserve`, `CommitReservation` and
`CancelReservation`.

`AbilityRuntimeState.CooldownRemaining` is the sole cooldown counter for catalog abilities. The legacy `Combatant.Cooldown` field is retained only for the ScriptableObject starter-skill fallback; the catalog executor owns catalog ability cooldowns. It must not deduct a resource before reservation succeeds, must
release a reservation when no target effect is applied, and must commit only after at
least one target effect succeeds.

## Stage 3 — passive battle lifecycle

`ApplyPassiveBattleIntegration.py` runs after combat, ATB and auto-battle patches in the
disposable Unity copy. It loads `Resources/GLIKA_AbilityCatalog.v2.json`, parses named
trigger/effect/target values through `PassiveDefinition.TryCreateFromCatalog`, registers
each configured passive against its owning combatant, and creates a fresh event bus for
each battle/replay.

The runtime publishes all ten declared events: `BattleStart`, `TurnStart`,
`BeforeAttack`, `AfterAttack`, `BeforeDamage`, `AfterDamage`, `AfterHeal`,
`AllyDeath`, `EnemyDeath`, and `TurnEnd`. Dispatch is scoped by participant:
turn/attack events require the owner to be the event source; damage/heal events require
the owner to be source or target; death events are delivered to living units on the
appropriate team. The adapter receives the complete event, so a defender's BeforeDamage/
AfterDamage passive can target the actual attacker rather than an arbitrary opponent.
This prevents every registered passive from firing on every unit's turn or every unrelated attack.

Internal cooldowns tick once at the owner's `TurnStart`. Activation chance and per-battle
activation limits remain enforced by `PassiveEventBus`. Death events are deduplicated
per combatant. Passive-generated events are non-reentrant to prevent a passive from
recursively triggering an unbounded chain; deaths caused by passive effects are drained
after the active dispatch completes.

The adapter currently supports single-target `Damage`, `Heal`, `Shield`,
`BuffAttack`, `ApplyBurn`, `Freeze`, `Stun` and `Cleanse`. Offensive passives must
use `EnemySingle`; support passives must use `Self`, `AllySingle`,
`AllyLowestHpRatio` or `SelfOrAlly`. Area targets, `DebuffAttack` and `Summon`
are rejected during catalog construction rather than partially applied.

The current 30-creature source catalog has empty `passives[]` arrays. Runtime hooks and
catalog loading are wired, but **no creature passive is active until a validated passive
entry is authored in the catalog**. This implementation must not be described as a
finished or balanced passive roster.

## Stage 4 — integration boundary

The generated `BattlePrototype` routes catalog-backed legacy signature skills through
`AbilityExecutor` using a battle-local adapter. Legacy `signatureSkill` remains the
compatibility source of truth for the current 30 creatures. ScriptableObject-only starter
skills retain their legacy fallback. Mana/Energy, multi-active selection and area targeting
remain unavailable.

## Stage 5 — verification

Run `python GLIKA-SUMMONERS-PATCHES/validate_ability_system.py`, followed by static
validation and the Unity C# compile workflow. A successful compile is not a substitute
for PlayMode or physical-device testing. Android APK/player builds are separate and are
not part of this integration increment.


## PlayMode coverage prepared — 2027-01-01

The ability installer places the contracts and passive policies in the `GLIKA.Summoners.Abilities` assembly in the disposable Unity copy. The passive integration patch adds `PassiveRuntimePlayModeTests.cs` to the existing PlayMode test assembly, with coverage for all ten owner/trigger mappings, duplicate registration, cooldown, deterministic chance, activation caps, target selection/fallbacks, death de-duplication, and invalid catalog entries. The PlayMode job remains gated by `UNITY_HEADLESS_CI=true`; these tests are authored and compile-checked, not yet reported as executed.
