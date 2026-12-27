# GLIKA: SUMMONERS — Progression / skill data audit

Status: data contract inspected; runtime consumption is not yet demonstrated.

## Source facts
- CreatureDefinition stores identity, element, role, base stats and a SignatureSkill reference.
- SkillDefinition stores effect enum, power, cooldown and duration.
- The effect enum currently contains Damage, HealLowestAlly, GrantShield, ApplyBurn, Freeze and Stun.
- BattlePrototype's inspected execution path uses guardian-name conditions and local constants instead of reading SignatureSkill and its SkillDefinition values.

## Risks
- Balance changes in ScriptableObjects may have no effect in battle.
- Summoning/collection may show a creature whose configured skill differs from its runtime skill.
- Upgrade/level progression may update CreatureDefinition-derived stats while hard-coded skill power/cooldown remains unchanged.
- Missing or null SignatureSkill references may silently fall back to generic labels or hard-coded behavior.

## Required data-flow contract
Summon/catalog -> CreatureDefinition -> SignatureSkill -> SkillDefinition -> battle resolver -> combat result -> battle reward/progression save.
The same stable creature/skill IDs must be used by collection, squad, UI, combat and save data. Never use localized display names as IDs.

## Acceptance checks
1. Every summonable creature has a non-null SignatureSkill and unique stable ID.
2. Every SkillDefinition effect enum value has exactly one supported resolver path.
3. Power, cooldown and duration values are validated (non-negative; duration policy explicit).
4. Collection and squad screens show the same skill definition that combat resolves.
5. Level/upgrade scaling is documented and applied once, not duplicated in both data and runtime.
6. Save/load preserves creature identity and skill selection; missing catalog entries fail visibly and safely.
7. Replaying a stage does not duplicate skill unlocks, progression rewards or status state.
8. Balance tests cover minimum/maximum values and null/missing references.

## Exit criteria
Add catalog validation for missing/duplicate IDs and missing skills, then Unity tests that summon, equip, enter battle, execute skill, finish battle, save, reload and verify the same creature/skill data. Do not infer this from a JSON/catalog static check.
