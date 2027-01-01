# GLIKA: SUMMONERS — Creature Catalog Architecture

**Status:** design + first data batch only. Not connected to Unity runtime; no summon, collection, combat or save behavior is implemented by this file.

## Catalog target

The full catalog contains 1,000 distinct gameplay creatures, not skins or recolors:

| Rarity | Target count | Share of catalog |
|---|---:|---:|
| Common | 500 | 50% |
| Uncommon | 280 | 28% |
| Rare | 150 | 15% |
| Epic | 60 | 6% |
| Legendary | 10 | 1% |
| **Total** | **1,000** | **100%** |

These are catalog composition targets, not summon probabilities. Summon odds remain a separate design setting.

## Data axes

- **Faction:** Crownward, Wildborn, Stoneforged, Arcanum, Umbral.
- **Class:** Defender, Warrior, Ranger, Mage, Healer, Assassin, Summoner, Commander.
- **Element:** Fire, Nature, Earth, Ice, Electric.
- **Rarity:** Common, Uncommon, Rare, Epic, Legendary.

Rarity and class are independent. Every character is a distinct gameplay unit with a stable ID, stats and signature skill. The eight classes are design labels; they must not be forced into the current five-value `CreatureRole` enum without an explicit combat-role mapping.

## Stable IDs

Format: `GLK-{RARITY}-{NNN}`, where rarity codes are CMN, UNC, RAR, EPC and LGD. IDs are permanent identifiers for saves, roster references and skill ownership. Display names may change; IDs must not.

## First batch

The accompanying JSON contains 30 draft entries:

| Rarity | Entries |
|---|---:|
| Common | 15 |
| Uncommon | 8 |
| Rare | 4 |
| Epic | 2 |
| Legendary | 1 |

All 30 creature IDs and all 30 signature-skill IDs are unique within this batch. The names, lore and skill values are initial design data, not playtest-balanced final values.

## Integration requirements

1. Extend `CreatureDefinition` with rarity, faction and class while preserving existing serialized fields and current five starter assets.
2. Add a validated catalog registry that rejects duplicate or empty IDs and unknown enum values.
3. Keep the eight gameplay classes separate from the current combat role; add a deliberate mapping or revise combat targeting rules after reviewing every skill.
4. Store owned creature IDs and duplicate/shard data in a versioned save migration. Do not discard legacy IGNIS, SHIP, BRUM, FROST or VOLT progress.
5. Keep summon odds, pity counters and scroll definitions in a separate configuration; do not encode probability in the creature catalog.
6. Integrate the selected owned roster into battle only after catalog and save migration tests pass.
7. Validate 1,000 unique IDs, all references, positive stats, skill IDs and rarity totals in automated static tests.

## Explicit non-goals for this stage

- No changes to `BattlePrototype.cs`.
- No changes to `CampaignProgress.cs` or save version.
- No summoning UI, random roll, pity, duplicate conversion or economy.
- No Unity Editor/Play Mode run and no Android/Windows build.
- No edits to the protected `main` branch.
