# GLIKA: SUMMONERS — Collection / Squad / UI modules

This patch workspace is split into three focused folders:

- `Collection/` — persistent per-copy ownership, duplicate shard rewards, legacy import, experience/levels, view preferences, filters and sorting.
- `Squad/` — five-slot roster assignment, uniqueness checks, removal, swapping and squad validation.
- `UI/` — collection list, fighter cards, rarity/class/favorite/new/duplicate filters, sort controls and squad slots.

`ApplySummoningSystem.py` copies these source files into the disposable `GLIKA-SUMMONERS-UNITY` workspace and patches the battle controller there. It never writes into `НЕ ТРОГАТЬ/GLIKA-SUMMONERS-UNITY`.

## Persistence contract

The collection uses `Application.persistentDataPath/glika_collection_roster.json`, with a backup file and a claimed-reward ID ledger. Each owned copy has a unique `InstanceId`; squad slots refer to that instance ID rather than only to the creature catalog ID.

## Current static data scope

The catalog validator currently validates a 30-creature draft batch against a 1,000-creature target roster. The full 1,000 creature catalog and production portrait assets are not complete yet.

Basic summon claims require a persisted `BASIC_SUMMON_SCROLL` and refund it if collection persistence fails. Scroll acquisition and the player-facing summon screen remain unintegrated; no free summon path is exposed.

## Verification boundary

GitHub Actions and GitLab CI run static patch generation and source validation only. APK/Android and Unity player builds remain skipped unless the user explicitly authorizes them. Static checks do not prove runtime behavior on a device.
