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

Basic summon claims require a persisted `BASIC_SUMMON_SCROLL` and refund it if collection persistence fails. The final `ApplyCreatureArt.py` step also runs `ApplySummonAccess.py` and `ApplyMenuArt.py`: the player-facing summon screen is installed, the first launch grants three basic scrolls once, and first stage clears grant basic/rare/legendary scrolls according to stage type. The summon overlay is installed by `ApplySummonCinematics.py` after a successful persisted reward. These paths are statically validated; runtime behavior still requires Unity/Android testing.

## Verification boundary

GitHub Actions runs static patch generation and source validation, plus a Unity Editor C# compile-only job on `claude/review-fixes` when CI credentials are available. This compile job does not build a player or APK. Android/player builds remain separate and require explicit authorization. Static checks and compile-only success do not prove runtime behavior on a device.
