# Progression — implemented prototype and remaining work

## Runtime status

The following systems are implemented in source and persist locally:
- Campaign stage unlocks and completion.
- Summoner level and total XP.
- Individual XP and levels for IGNIS, SHIP, BRUM, FROST and VOLT.
- Gold balance, equipment inventory and per-guardian equipped items.
- Seven derived achievements.
- Versioned JSON save with temporary-file replacement, backup copy and recovery from a damaged primary save.

These systems have passed repository-level source checks. They have not yet been exercised in Unity Play Mode or on Android.

## Campaign rewards
The 15 campaign stages have fixed first-clear reward values in `CampaignCatalog`. A successful first clear awards its configured gold and XP, advances the highest completed/unlocked stage and grants the same XP amount to all five guardians. Defeat does not grant victory rewards. Replaying a cleared stage is allowed and increments the total victory count, but does not award the stage's gold or XP a second time.

## Levels and stat growth
- New guardians start at level 1.
- Level is derived from cumulative XP, with a cap of 100.
- XP threshold for level L is `100 × (L − 1) + 25 × (L − 1) × (L − 2)`.
- Each guardian's HP, Attack and Defense are multiplied by 3.5% per level after level 1.
- Summoner level is derived from total campaign XP.
- Victory logs report summoner and guardian level-ups.

## Equipment and shop
Five fixed equipment definitions are available:
- Matrix Core — +20 HP, +2 Attack, +1 Defense.
- Emerald Cloak — +10 HP, +4 Defense, +1 Speed.
- Volt Talisman — +2 Attack, +1 Defense, +4 Speed.
- Titan Plate — +35 HP, +7 Defense, −1 Speed.
- Ignis Sigil — +7 Attack, +1 Speed.

Equipment is bought with earned gold. Each item instance can be equipped to only one guardian at a time; replacing a guardian's item returns the previous item to inventory. Equipped bonuses are applied to battle attributes. The shop and guardian selection are available before starting a stage.

## Achievements
The codex derives seven achievements from saved campaign state:
- First Signal — complete stage 1.
- Ashes of the Alpha — complete stage 5.
- Heart of Deepwood — complete stage 10.
- End of the Matrix — complete stage 15.
- Battle-Hardened — win 10 battles.
- Fully Equipped — equip all five guardians.
- Guardian Ascension — raise any guardian to level 5.

## Save behavior
- Save schema version: 2.
- Main save file: `glika_campaign_save.json` in Unity's `Application.persistentDataPath`.
- Writes go through a temporary file.
- Before replacing an existing save, the previous file is copied to `.bak`.
- If the primary save cannot be read, the backup is loaded and copied back when possible.
- Save writes return failure to the battle flow; the stage reward is rolled back in memory when persistence fails.

## Still required
- Deterministic EditMode tests for XP thresholds, repeated rewards, equipment ownership and save recovery.
- Actual Android storage and reinstall/upgrade migration tests.
- Balance review of repeat-clear rewards, XP pacing, gear costs and stage scaling.
- Skill ranks, equipment slots/rarity, dungeon reward tables and optional challenges are not implemented.
- The runtime roster and skills are still partly hard-coded in `BattlePrototype`; ScriptableObject data is not yet the single source of truth.
