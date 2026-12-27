# Creature and skill data

Creature stats and signature skills use dedicated ScriptableObject types:
- `CreatureDefinition`: stable ID, display name, element, role, base stats, accent color, portrait and lore;
- `SkillDefinition`: display name, description, effect type, power, cooldown, duration, secondary burn power and optional chain-target settings.

The starter assets are generated under `Assets/Resources/GLIKA/Creatures` and `Assets/Resources/GLIKA/Skills`. Use **GLIKA → Summoners → Create Starter Roster** in the Editor to create or repair the five starter assets. The operation is idempotent and validates that every starter fighter has a valid signature skill.

`BattlePrototype.BuildCombatants()` loads the complete five-member starter set from `Resources/GLIKA/Creatures`. It transfers each `CreatureDefinition.SignatureSkill` into its runtime combatant. If any starter definition is missing, it falls back to the complete legacy roster rather than mixing configured and placeholder fighters.

The skill dispatcher reads power, cooldown and duration from the referenced asset. It supports Damage, HealLowestAlly, GrantShield, ApplyBurn, Freeze and Stun. IGNIS uses a 3-turn burn with 10 damage per tick; VOLT can chain half-power damage and stun to a second surviving enemy. The existing `DealDamage` pipeline, shield absorption, health bars and boss control resistance remain in use.


## Stable identity in battle

`CreatureDefinition.CreatureId` is the persistent gameplay identity. `DisplayName` is presentation-only and may be localized or changed without breaking progression. `BattlePrototype.CreatureSpec` now carries both values separately, and runtime combatants retain `CreatureId` for equipment, level, saved health, and victory records. Do not use a display name as a save key or catalog foreign key. Enemy presentation names remain separate from player-owned creature IDs.
