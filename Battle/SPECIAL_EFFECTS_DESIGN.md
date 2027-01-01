# GLIKA: SUMMONERS — combat signature effects specification

Status: design contract for implementation; not yet implemented in runtime.
Date: 2027-01-01. Source: approved game plan, section «Бой».

## Current runtime boundary

The current ability adapter supports Damage, Heal, Shield, BuffAttack, ApplyBurn, Freeze, Stun and Cleanse. The ability contract/adapter explicitly rejects unsupported DebuffAttack, Summon and area-target rules. Do not silently map signature effects to superficially similar effects: doing so would lose their promised semantics.

## Signature effects

| Effect | Required behavior | Targeting | Duration / limits |
|---|---|---|---|
| Взлом (Hack) | Prevent the affected enemy from using an active skill; basic action remains available unless separately approved. | One enemy | 1 enemy turn; boss resistance explicit and data-driven |
| Перезапись (Rewrite) | Exactly one declared mode: lower enemy Defense OR raise one ally stat. Never infer mode from target alone. | One enemy or one ally | Duration from ability data |
| Глитч (Glitch) | Select only from an explicit authored list of effects. Each outcome has known target rule and magnitude. | Defined by outcome | Deterministic injectable RNG in tests |
| Сеть (Network) | Apply a team-wide positive modifier to all living allies; independent runtime state per recipient. | All living allies | Data-driven duration and stack/refresh policy |
| Стирание (Erase) | High-impact finisher with distinct execution rule; boss cap/resistance documented, not accidental immunity. | One enemy / boss | Explicit resource and cooldown costs |

## Shared implementation rules

1. Effect IDs and display strings are separate; Russian labels are localized, IDs remain stable.
2. Power, duration, cooldown, resource cost, target rule, stack policy and boss policy belong to ability data.
3. Unknown effect IDs and invalid target combinations fail closed.
4. Expiration is turn-based and tied to affected-unit turns, not frame time or global Time.timeScale.
5. Death, cleanse, summon replacement, battle end and save/load must not leave orphaned modifiers.
6. Auto-battle must not waste a turn on an invalid target.
7. Every effect needs focused PlayMode and deterministic pure-logic tests.

## Safe implementation order

- Resolve the existing ability-contract overlap with PR #2 before editing Abilities/AbilityContract.cs and Abilities/PassiveEventBus.cs.
- Implement Hack and Rewrite on the existing single-target adapter first.
- Add Glitch after deterministic effect selection and test RNG are available.
- Add Network only after multi-target execution and per-recipient state exist.
- Add Erase last, after boss rules and finisher balance can be tested.
- Do not change protected Unity source or build APK as part of these tasks.

## Acceptance checklist

- [ ] Hack blocks enemy skill exactly for one enemy turn and does not freeze ATB permanently.
- [ ] Rewrite supports both explicitly declared modes and expires correctly.
- [ ] Glitch chooses only from its authored outcome list; seeded tests cover every outcome.
- [ ] Network affects every living ally exactly once and has documented stacking/refresh behavior.
- [ ] Erase has explicit cost, cooldown, boss cap/resistance and kill/overkill behavior.
- [ ] Auto-battle, ×2 speed, pause, cooldown tick and turn-order UI remain consistent.
- [ ] Existing Burn/Freeze/Stun/Heal/Shield/Cleanse behavior remains unchanged.
