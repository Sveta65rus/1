# Fighter-to-Battle Runtime Handoff — verified audit

**Scope:** inspect the current Unity runtime on feature/summoners-gameplay-hardening; prepare the three parallel workstreams.
**Status:** source audit completed; runtime integration NOT implemented or Unity-tested in this commit.

## Verified source facts

The Unity project is stored under НЕ ТРОГАТЬ/GLIKA-SUMMONERS-UNITY. This folder is explicitly protected and must not be edited by this workstream. Changes here are documentation/patch-planning only until the owner authorizes a controlled patch application.

### Current battle roster and stat path

BattlePrototype.BuildCombatants() creates allies exclusively from the hard-coded PlayerRoster array:

| Fighter | Element | Base HP | ATK | DEF | SPD |
|---|---|---:|---:|---:|---:|
| IGNIS | FIRE | 125 | 24 | 13 | 18 |
| SHIP | NATURE | 145 | 13 | 17 | 15 |
| BRUM | EARTH | 175 | 17 | 23 | 8 |
| FROST | ICE | 120 | 19 | 12 | 17 |
| VOLT | ELECTRIC | 112 | 21 | 11 | 23 |

CreateCombatant() then applies ally level growth (3.5% per level above 1), equipped item bonuses, and saved health permille. Enemy stats use stage scaling; boss scaling is applied separately. These existing progression/equipment/health rules must remain intact.

### Missing handoff

CreatureDefinition already exposes CreatureId, DisplayName, Element, Role, MaxHealth, Attack, Defense, Speed, and SignatureSkill. SkillDefinition exposes DisplayName, Description, Effect, Power, Cooldown, and Duration.

- BuildCombatants() does not load or resolve any CreatureDefinition; it uses PlayerRoster.
- CreateCombatant() takes CreatureSpec, not CreatureDefinition.
- Combatant has no definition/skill reference.
- PlayerAction(skill) resolves skills by hard-coded fighter name and constants.
- The six SkillEffect enum values are not dispatched by the battle runtime.
- The inspected tree contains .gitkeep placeholders in the Creature and Skills ScriptableObject asset folders; no actual fighter/skill asset set was found in that tree.

Therefore the configured ScriptableObject stats/abilities are currently not the source of truth for battle. Do not claim that fighters are already transferred from the collection/catalog.

## Existing ability behavior that must be preserved during migration

| Fighter | Current runtime behavior |
|---|---|
| SHIP | Heal the living ally with the lowest HP ratio; up to 40 HP |
| BRUM | Add up to 55 shield to self; shield cap = 50% max HP |
| IGNIS | Deal 2× attack power, then apply 3 turns of 10 burn damage if target survives |
| FROST | Deal 2× attack power, then apply one-turn freeze if target survives |
| VOLT | Deal 2× attack power, one-turn stun, then chain half power to the weakest other living enemy and stun it if it survives |

All offensive skill damage still passes through the existing DealDamage pipeline: elemental multiplier, defense, defend reduction, shield absorption, health update, and damage visuals. Boss control resistance uses BossControlCooldown. Status ticking/turn skipping already exists and must not be duplicated.

## Required implementation contract

1. Resolve the selected roster fighter by stable CreatureId, not display name or array index.
2. Build the battle combatant from CreatureDefinition values. Keep current level growth, equipment additions, saved health, stage scaling, and boss multipliers as explicit layers on top of base definition stats.
3. Attach SignatureSkill to the runtime combatant. Validate missing/null definitions and missing skills with a visible diagnostic; never silently substitute a different fighter.
4. Route skill activation through one effect dispatcher for all six SkillEffect values:
   - Damage: use the existing DealDamage pipeline.
   - HealLowestAlly: clamp to missing HP and select only living allies.
   - GrantShield: preserve shield cap semantics; define whether cap remains 50% max HP before changing balance.
   - ApplyBurn: apply duration/power from the skill asset; tick through the existing burn status path.
   - Freeze / Stun: use existing boss-resistance and turn-skip paths; do not stack duplicate status handlers.
5. Read cooldown from the skill definition; preserve cooldown decrement timing and ensure unsuccessful/no-op skills do not consume a turn or cooldown.
6. HUD name/description/cooldown must come from the same skill definition used by the resolver.
7. Keep enemy and boss special abilities compatible; player skill migration must not overwrite enemy AI behavior.
8. Persist only stable fighter IDs and progression state; never serialize transient runtime object references.

## Verification matrix — must pass before calling this complete

- [ ] Every owned fighter resolves to exactly one definition and one signature skill.
- [ ] Unknown/duplicate IDs, null definition, and null skill fail safely with actionable diagnostics.
- [ ] Base HP/ATK/DEF/SPD match assets before modifiers.
- [ ] Level growth, equipment bonuses, saved HP, stage scaling, and boss scaling remain unchanged.
- [ ] Damage skill uses elemental advantage/resistance, defense, guard, shield, health bars, and damage log.
- [ ] Heal handles full-health team, dead allies, ties, and heal overflow.
- [ ] Shield handles cap, repeated use, and shield absorption.
- [ ] Burn ticks exactly once per affected turn and expires at the configured duration.
- [ ] Freeze and stun skip exactly the intended turns; boss resistance remains effective.
- [ ] Cooldown is correct at 0/1/max, and UI matches actual resolver cooldown.
- [ ] Enemy roster, enemy skills, boss phases, rewards, save/load, and campaign progression regressions pass.
- [ ] Unity Editor compile + Android ARM64 build + on-device battle smoke test pass.

## Workstream split

- **UI:** display the selected fighter's real definition and signature-skill metadata; show actual cooldown and target requirements.
- **Battle:** implement definition-to-Combatant handoff and a single effect dispatcher while preserving existing damage/status pipelines.
- **Progression:** guarantee stable IDs, asset completeness, ownership/level/equipment/health persistence, and validation of roster-to-definition mapping.

## Honest completion status

This is a verified source audit and implementation contract only. No protected Unity source was changed, no runtime handoff was committed, and no Unity compilation, Android APK, or device gameplay test has been performed by this commit.