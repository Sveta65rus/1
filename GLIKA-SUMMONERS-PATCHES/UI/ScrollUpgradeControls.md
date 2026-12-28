# Collection UI: shard upgrades and summon scrolls

## Fighter upgrade
- Show star rank (1–10), shard balance, next upgrade cost and disabled state when unaffordable/maxed.
- Upgrade applies only to the selected owned `InstanceId`.
- On save failure, show an error and refresh the restored shard/star values.
- Never upgrade every duplicate of the same catalog creature at once.

## Summon scrolls
- Show separate counts and actions for BASIC, RARE and LEGENDARY scrolls.
- Rare scroll: guaranteed Rare or better.
- Legendary scroll: guaranteed Legendary.
- Show resulting fighter, rarity and remaining count after successful persisted claim.
- Do not display a working button until inventory consumption and atomic reward claim are wired.

UI runtime integration and device verification remain outstanding.
