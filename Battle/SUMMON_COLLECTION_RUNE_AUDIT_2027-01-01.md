# GLIKA: SUMMONERS — summon, collection and rune audit

Date: 2027-01-01  
Audited HEAD before this audit: `b3290870886d9fa777acbc5453b6f0d394807670`  
Scope: catalog/probability/rune source review. No save schema, balance, UI or Unity source was changed.

## Summon catalog and probability checks

- The catalog contains 30 records: Common 15, Uncommon 8, Rare 4, Epic 2, Legendary 1. IDs are unique according to the catalog summary.
- All 18 approved starter names are present. Their element distribution is Fire 5 / Water 4 / Earth 5 / Air 4.
- The probability file defines three scrolls, each totaling exactly 10,000 basis points:
  - BASIC: Common 55%, Uncommon 28%, Rare 12%, Epic 4.5%, Legendary 0.5%.
  - RARE: Rare 70%, Epic 25%, Legendary 5%.
  - LEGENDARY: Legendary 100%.
- Every positive-weight rarity currently has at least one creature in the catalog.
- The summon flow selects rarity first and then a creature uniformly within that rarity. This means per-creature odds differ by rarity because pool sizes differ; that is the declared two-stage algorithm, not a flat per-creature roll.
- The reward transaction consumes a scroll before granting the reward; if reward persistence fails, the scroll is refunded and the same result is not automatically rerolled. Reward IDs protect against duplicate claims. Duplicate creatures remain separate instances and grant shards.

## Rune model traced

- RuneCatalog defines 24 runes: four sets (VIGOR, FURY, BASTION, SWIFT), six slot-specific pieces per set.
- Set thresholds are 2 / 4 / 6 pieces for +5% / +10% / +15% to the corresponding stat. The current function returns the highest reached tier, not cumulative bonuses.
- Rune loadouts are per collection InstanceId and contain six slots. Inventory changes are persisted with rollback on save failure.
- `FixRuneEquipNoOp.py` runs after `ApplyRuneSystem.py` in the CI patch sequence. It moves the already-equipped check ahead of the inventory check, so re-equipping the same rune is a successful no-op even though its inventory quantity is zero. `validate_combat_mechanics.py` checks this ordering.
- Upgrade levels are keyed by RuneId, not by an individual physical copy: all copies of the same rune type share the same +0..+15 level. The multiplier is x1.0 at +0 through x2.5 at +15; the next upgrade cost rises from 100 to 1500 gold.
- First-clear rewards grant one rune on a normal stage and two on a boss stage. Save migration v4→v5→v6 marks already-completed stages as having claimed their rune drops, so old saves do not receive retroactive drops.

## Confirmed presentation issue — Russian-only UI

The rune UI currently exposes English strings directly:
- `RuneDefinition.Name` values such as “Vigor Core”, “Fury Edge” and “Bastion Crown” are concatenated directly into purchase/upgrade messages.
- Set IDs such as `VIGOR`, `FURY`, `BASTION`, `SWIFT` are shown directly in the set summary.
- The stat labels `HP`, `ATK`, `DEF`, `SPD` and the battle-log prefix `RUNE DROP` are also emitted as English.
- The collection UI has a local `T(value)` wrapper for `GlikaRussianLocalization.Translate`, but these rune-name/set-name paths do not call it.

This conflicts with the project note requiring all visible hero, skill and item names to be Russian while keeping internal IDs stable. Do not rename internal RuneIds or SetIds. The safe correction is a display-name/localization mapping applied to the generated collection UI and battle log, with a validator that rejects untranslated rune/set labels. The collection UI and CI workflow are shared integration surfaces touched by PR #2; do not edit them until Claude's ownership response and the PR overlap are reconciled.

## Verification boundary and next step

- This was a source/data audit only. No Unity PlayMode, save/reload test, summon-roll simulation in Unity, Android build or device rendering was performed.
- Existing static validation checks probability totals, catalog structure, rune save markers, upgrade arithmetic and idempotent equip ordering, but it does not prove persistence behavior on device.
- Next: after PR #2 coordination, localize rune display strings without changing IDs, then add EditMode/PlayMode tests for equip/unequip rollback, same-rune no-op, per-instance six-slot isolation, shared RuneId upgrade behavior, set thresholds, first-clear idempotency and save migration.
- Keep `main`, the pinned baseline and `НЕ ТРОГАТЬ/GLIKA-SUMMONERS-UNITY/` read-only. No APK/player build.
