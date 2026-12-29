# GLIKA: SUMMONERS — Creature and Skill Balance Audit

Date: 2026-12-28  
Scope: the current draft `CreatureCatalog.v1.json` only. This is a static data audit, not a live gameplay balance certification.

## Catalog coverage

- 30 creature records are present toward the planned 1,000.
- Rarity: 15 Common, 8 Uncommon, 4 Rare, 2 Epic, 1 Legendary.
- Elements: Fire 8, Nature 6, Earth 4, Ice 6, Electric 6.
- Roles/classes: Warrior 4, Healer 4, Ranger 3, Defender 5, Assassin 4, Summoner 3, Mage 4, Commander 3.
- All 30 creature IDs and signature-skill IDs are unique; the catalog validator checks required positive stats and valid effect/target combinations.

## Base-stat envelope

| Stat | Minimum | Maximum | Mean |
|---|---:|---:|---:|
| HP | 96 | 238 | 141.0 |
| Attack | 11 | 36 | 20.6 |
| Defense | 8 | 31 | 16.1 |
| Speed | 6 | 27 | 16.4 |

The current sample has a visible rarity progression in most combat stats, while keeping role trade-offs: Defenders trend toward HP/Defense and lower Speed; Assassins/Rangers tend toward Attack/Speed and lower durability. These are descriptive observations, not proof of fair matchups.

## Skill coverage

| Effect | Count | Targeting / behavior |
|---|---:|---|
| Damage | 15 | Single enemy, existing damage pipeline |
| Heal | 4 | Lowest living ally HP ratio; never exceeds missing HP |
| Shield | 5 | Self or selected ally; capped at 50% max HP |
| Buff | 3 | Self or selected ally; attack bonus, 3-turn duration in current data |
| ApplyBurn | 1 | Ketta: 2 turns, 8 secondary damage per tick |
| Freeze | 1 | Lysette: 1-turn control |
| Stun | 1 | Varka: 1-turn control plus 50% chain to another living enemy |

Role identity checks: all 4 Healers have Heal, all 5 Defenders have Shield, and all 3 Commanders have Buff. The remaining roles use direct damage or the three secondary/control effects.

All 30 current skills have a 3-turn cooldown. Damage skill power ranges from 1.10 to 2.10; healing from 0.16 to 0.32; shielding from 0.18 to 0.36; buffs from 0.08 to 0.18. Power is a scale consumed by the runtime (attack-based for damage, max-HP-based for healing/shield, attack-based for buff).

## Integration checks

The generated battle runtime now carries skill effect, power, cooldown, duration, secondary burn power and chain settings through:
`CreatureCatalog → SummonService → CreatureSpec → Combatant → ApplyCatalogSignatureSkill`.

The generator injects the required fields into the original `Combatant` declaration and initializes them from `CreatureSpec`. Ally selection has a blue ring, enemy selection retains a green ring, and ordinary attacks reject ally targets. The effect dispatcher routes damage through the existing damage pipeline and reuses existing burn/freeze/stun turn handling.

## Remaining verification

- The GitHub validation-only workflow has passed on all three parallel branches after the Combatant field-injection correction. It runs Python/C# syntax checks, generated-patch validation, Unity project static checks, catalog/probability checks and fighter-to-battle handoff checks.
- The GitLab mirror validation jobs check Python/JSON/C# syntax and required generator markers; they do not compile the full Unity project.
- No APK build was requested or run. No Unity Play Mode, device test, or gameplay telemetry has been used.
- This is 30/1,000 draft coverage. The remaining 970 creature records, skill variety, AI use of the full catalog, and real-matchup tuning remain open.

Do not interpret static validation as proof that the skills feel balanced in live combat. Next balancing gate is a deterministic battle test matrix covering equal-level matchups, rarity gaps, elemental modifiers, shield caps, healing caps, burn ticks, control resistance, chain target selection, cooldown timing, and save/load of squad state.
