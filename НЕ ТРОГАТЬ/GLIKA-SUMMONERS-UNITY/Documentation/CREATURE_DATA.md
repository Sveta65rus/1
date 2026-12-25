# Creature and skill data

Creature stats and signature skills now have dedicated ScriptableObject types:
- `CreatureDefinition`: stable ID, display name, element, role, base stats, accent color, portrait and lore;
- `SkillDefinition`: display name, description, effect type, power, cooldown and duration.

After opening the project in Unity, use **GLIKA → Summoners → Create Starter Roster** to generate editable starter assets for IGNIS, SHIP, BRUM, FROST and VOLT, plus their signature skills. The menu is idempotent and does not overwrite existing assets.

The battle prototype still uses its local placeholder roster until the next integration pass connects the runtime combatants to these assets.
