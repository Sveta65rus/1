# Fighter-to-Battle Handoff — corrected implementation audit

**Audit scope:** GitHub work branches and their disposable-build patch pipeline. The protected Unity source under `НЕ ТРОГАТЬ/GLIKA-SUMMONERS-UNITY` was not edited directly.

## Correction to the previous audit

The earlier audit inspected the unchanged `BattlePrototype.cs` and did not fully account for `GLIKA-SUMMONERS-PATCHES/ApplySummoningSystem.py`. That patch generator already performs a real collection-to-battle handoff in the disposable Unity copy used by GameCI. The statement that there was no fighter handoff at all was incomplete.

## Existing handoff path — verified in the patch generator

`CreatureCatalog.v1.json` → `SummonService` → `CollectionRosterService` → `SquadRosterService` → `BattlePrototype.BuildCombatants()` → `CreateCombatant()` → `ApplyCatalogSignatureSkill()`.

- The battle reads owned collection instances and five squad slots.
- Each assigned instance is resolved by `InstanceId`; stats and signature-skill data are looked up by stable catalog `CreatureId`.
- The runtime combatant receives the catalog's base stats, skill name/effect/power/cooldown/target rule and collection level.
- Existing starter `PlayerRoster` remains as a fallback when no valid squad members are assigned.
- `CollectionRosterService.GrantSquadExperience()` awards squad XP only after a saved first-clear victory.
- Enemy and boss creation continues through the existing enemy roster and campaign-stage scaling.

## Catalog audit — current checked data

| Check | Result |
|---|---:|
| Current catalog records | 30 / target 1000 |
| Unique stable creature IDs | 30 / 30 |
| Missing or invalid base stat fields | 0 |
| Missing signature-skill records | 0 |
| Damage skills | 18 |
| Heal skills | 4 |
| Shield skills | 5 |
| Buff skills | 3 |

The 1000-creature target is not complete: the repository currently contains a 30-creature draft batch. The catalog is not a finished 1000-creature roster.

## Runtime stat rules

- Catalog HP/ATK/DEF/SPD are the base values for summoned fighters.
- Collection instance level is transferred into `CreatureSpec`; battle growth is currently 3.5% per level above 1 for HP/ATK/DEF. Speed receives equipment bonus but no level multiplier in this path.
- Enemy stage scaling and boss multipliers remain separate from player growth.
- Equipment lookup, saved-health lookup, and victory health-save IDs now use stable `CreatureId` rather than a summoned display name.
- Legacy five-fighter progression remains supported. The new collection service separately tracks instance level/experience.

## Skill behavior and remaining split

The summoned JSON catalog currently supports exactly four runtime effects:

| Effect | Runtime behavior |
|---|---|
| Damage | Scaled attack power through the existing `DealDamage` pipeline |
| Heal | Heals the living ally with the lowest HP ratio; capped at missing HP |
| Shield | Adds shield to self or selected ally; cap remains 50% of target max HP |
| Buff | Adds an attack bonus; duration is 3 turns and the combat log now reports 3 turns |

Unknown JSON effects are now rejected instead of silently falling through to generic damage. Missing signature-skill data now logs an error and excludes that invalid fighter from the battle.

Important: the separate `CreatureDefinition` / `SkillDefinition` ScriptableObject system is still not the source of truth for this handoff. The starter asset factory creates five ScriptableObject definitions, but the summoned squad path reads the JSON catalog. The original five-fighter fallback still uses its legacy name-based skill code.

### Starter asset discrepancies still awaiting consolidation

- SHIP ScriptableObject factory power is 35; legacy battle healing is up to 40 HP.
- BRUM ScriptableObject factory power is 45; legacy battle shield gain is up to 55.
- IGNIS ScriptableObject factory duration is 2; legacy burn lasts 3 turns and deals 10 burn damage per turn after the initial hit.
- FROST and VOLT factory base skill values match their legacy initial damage/cooldown/duration, but VOLT's chain-target behavior is not represented by the current `SkillDefinition` fields.

The ScriptableObject model needs an explicit secondary-effect schema and a deliberate migration before it can replace the legacy code. Do not silently reinterpret its `Power` field.

## Persistence and data-integrity checks

- Stable catalog IDs are now carried through `CreatureSpec` and `Combatant`.
- Victory health-save IDs use `CreatureId`; `CampaignProgress.IsKnownCreature` now accepts a `GLK-` ID only if the catalog resolves it.
- Collection fighter XP is awarded by the collection service after a successful first-clear save.
- **Per-instance health is now implemented in the generated collection runtime:** `InstanceId` is carried through `CreatureSpec` and `Combatant`; `CollectionCreatureInstance` stores `HasHealthSnapshot` and `HealthPermille`; battle loads and saves each summoned copy's health by its own `InstanceId` after a successful victory; a defeat deliberately retains the previous health checkpoint so a retry does not load an entirely defeated squad. The legacy `CampaignProgress` health field remains keyed by stable `CreatureId` for the five-fighter fallback, while summoned collection copies use the per-instance snapshot.
- The legacy `PlayerRoster` fallback remains available when the custom squad is empty; it has not been removed.

## CI verification boundary

GameCI runs `ApplySummoningSystem.py` against a disposable copy of the protected Unity project, then performs C# syntax and catalog validation. The protected Unity source remains unchanged by these patch commits.

Static validation is not equivalent to Unity Play Mode, Android compilation, APK artifact creation, or device gameplay testing. Those remain separate acceptance gates.

## Remaining work — do not mark complete yet

- [ ] Decide whether `CreatureDefinition` / `SkillDefinition` will become the canonical data source or remain a separate legacy starter system.
- [ ] Consolidate the five starter abilities with the JSON catalog schema without losing IGNIS burn, FROST freeze, VOLT chain/stun, SHIP heal and BRUM shield behavior.
- [ ] Add per-instance health persistence or prevent duplicate copies of one creature from sharing a health record.
- [ ] Add deterministic tests for stat transfer, level growth, equipment, health restoration, target rules, no-op skills, cooldowns and each effect.
- [ ] Run Unity compilation, Android ARM64 APK build, and on-device battle tests.
- [ ] Expand the catalog beyond the current 30-record draft only after the runtime and balance schema are stable.

**Current status:** collection-to-battle transfer exists in the generated disposable runtime and has static CI coverage. Full ScriptableObject integration, per-instance health, complete starter-skill consolidation, Android APK and device verification are not yet complete.

## Starter ScriptableObject correction in the generated build

The build patch generator now normalizes the three known legacy asset mismatches in the disposable Unity copy only: IGNIS burn duration 2 → 3 turns, SHIP heal power 35 → 40, and BRUM shield power 45 → 55. The protected source asset factory remains unchanged. This keeps generated starter definitions aligned with the current legacy battle behavior without editing the protected project tree. VOLT chain behavior remains legacy-only because `SkillDefinition` has no chain-target schema.


## Ally-target support correction

The generated battle runtime now allows tapping a living ally to select them for `SelfOrAlly` shield and buff skills. A normal attack automatically falls back to a living enemy if an ally is selected, preventing accidental friendly fire. Heal skills continue to resolve their `AllyLowestHpRatio` rule automatically.


## Direct Unity source integration — 2026-12-28

The protected Unity source has now been edited with explicit approval, only on GitHub branch `feature/summoners-gameplay-hardening`. Latest source commit: `2fb2924631f1b1dfcb88b689761e7050ed8f1489`. The repository `main` branch was not changed.

- `BattlePrototype` now loads the complete five-member starter `CreatureDefinition` set from `Resources/GLIKA/Creatures`; it uses the legacy roster only if the set is incomplete, avoiding a mixed partial roster.
- Each runtime combatant receives its `SignatureSkill` reference. One dispatcher executes all six `SkillEffect` values and reads power, cooldown and duration from the skill asset.
- IGNIS burn is configured for 3 turns at 10 damage per tick; SHIP healing is 40; BRUM shield gain is 55; FROST retains damage plus one-turn freeze; VOLT retains damage plus one-turn stun and chains half power plus stun to a second surviving enemy.
- Ally selection is available for ally-target skills. Ordinary attacks are redirected to an enemy if an ally is selected.
- The editor factory now creates or repairs the five starter fighter/skill assets under `Assets/Resources/GLIKA`, validates their IDs/stats/skill tuning, and the Android build preflight invokes that factory before building.

**Verification boundary:** this source change has been pushed, but the latest GitHub Actions run is still pending. No successful Unity compile, APK artifact or on-device battle test is claimed yet. The 30-entry JSON summon catalog and its generated collection-to-battle path remain a separate workstream and are not yet merged into this source branch.


## Follow-up correction — direct starter combat integration (2026-12-28)

The GitHub source branch `feature/summoners-gameplay-hardening` now has direct Unity source integration for the five existing starter guardians. This is separate from the 30-record JSON summon/collection pipeline in the three parallel work branches.

- `BattlePrototype` loads the complete five-member `CreatureDefinition` roster from `Resources/GLIKA/Creatures` and uses the legacy roster only as an all-or-nothing fallback.
- Each starter runtime combatant receives its `SignatureSkill`; a single dispatcher reads the authored effect, power, cooldown, duration, secondary burn power and chain settings.
- IGNIS burn (3 turns, 10 per tick), SHIP heal (40), BRUM shield (55), FROST damage/freeze, and VOLT damage/stun/half-power chain are represented in the starter ScriptableObject assets.
- Ally selection now has a visible blue target ring; enemy selection retains its green ring. Ordinary attacks still cannot target an ally.
- Freeze/stun combat log now reports the configured duration instead of always saying “one turn”.
- The editor asset factory validates the five starter skill configurations before build.

Latest direct source code commit: `47fc474ef8e86b7f996ae35f40eadbfe5f954eff`. The follow-up validator commit is `edc5771439c02ce647cda56fa481823df6efd7af`.

**Verification:** GitHub Actions run #468 is a validation-only run (the workflow condition skips Android for commit messages containing `[validate-only]`). It was pending at the time of this update. Earlier runs #466 and #467 were cancelled before producing job results; they are not passing builds. No APK was requested or produced.

GitLab mirror pipelines #56, #57 and #58 are now confirmed **success** for the three mirror branches. These validate the mirror's Python/JSON/C#-syntax checks only; they do not compile the Unity project.

**Still open:** the direct ScriptableObject roster is currently the five starter guardians, not the 30 summoned JSON creatures. The JSON collection-to-battle path remains in the generator/mirror workstream and has not been merged into this direct Unity source branch. Full 1000-creature content, summon-screen/collection UI completion, automated runtime tests, Unity Play Mode and Android device testing remain outstanding. The Unity source branch `main` was not changed.


## Follow-up correction — all seven JSON skill effects (2026-12-28)

The summon/collection runtime has now been extended beyond the initial four-effect draft. The 30-record catalog currently uses these seven supported effects:

| Effect | Records | Runtime contract |
|---|---:|---|
| Damage | 15 | Existing damage/defense/element/shield pipeline |
| Heal | 4 | Lowest living ally HP ratio; capped at missing HP |
| Shield | 5 | Self or selected ally; 50% max-HP cap |
| Buff | 3 | Attack bonus with configurable duration (default 3 turns) |
| ApplyBurn | 1 | Initial damage, then configured burn ticks and duration |
| Freeze | 1 | Initial damage plus configured freeze duration |
| Stun | 1 | Initial damage plus configured stun; optional chain to a second surviving enemy |

Skill records now carry `durationTurns`, `secondaryPower`, `chainToNextEnemy` and `chainDamageRatio`. The runtime transfers those fields from catalog → `CreatureSpec` → `Combatant`; the dispatcher consumes them. The current draft assigns Ketta to burn (2 turns, 8 per tick), Lysette to freeze (1 turn), and Varka to stun (1 turn) with a 50% chain to another living enemy.

The generator also now patches the ally target ring and the configured freeze/stun duration in the disposable Unity copy. The direct Unity source branch has the corresponding ally marker and duration-log correction.

**Verification boundary:** this is code/data implementation, not proof of in-game behavior. GitHub validation-only workflow runs are queued/pending after the latest generator changes; earlier runs that failed were caused by a malformed Python string-replacement boundary, which was corrected by switching the embedded dispatcher to a raw multiline string. The corrected generator still needs a successful static CI result. GitLab mirror pipelines are running their static validation jobs. No APK, Unity Play Mode result or device test is claimed.


## Verification update — static checks only (2026-12-28)

- GitHub `feature/summoners-parallel-1`, run #511: **static validation passed**. Python patch syntax, generated disposable Unity runtime C# syntax, Unity project validation (170 checks), summon catalog/probability validation, and fighter-to-battle handoff audit all passed. Android and Windows jobs were skipped.
- GitHub `claude/review-fixes`, run #512: **static validation passed** with the same validation stages; Android and Windows jobs were skipped.
- GitHub `feature/summoners-parallel-2`, run #513: queued at the time of this update; no pass is claimed yet.
- GitLab `feature/summoners-ui`, `feature/summoners-battle`, and `feature/summoners-progression`: pipelines #95, #96 and #97 all **passed** their static mirror validation job.
- GitHub direct Unity source branch `feature/summoners-gameplay-hardening`, run #501: static Unity validation **passed**; Android was skipped.

Android APK generation is now explicit opt-in: it runs only for a manual workflow dispatch or a commit marked `[build-apk]`. No APK was built or uploaded. Static checks do not replace Unity Play Mode or real-device testing.


## Current consolidated status — 2026-12-28 (after direct-source Buff follow-up)

This section supersedes earlier checklist wording where later implementation notes had already completed an item.

### Confirmed implemented in the generated disposable runtime

- The collection-to-battle handoff resolves squad slots by owned-copy `InstanceId` and stable catalog `CreatureId`.
- Seven JSON skill effects are dispatched: Damage, Heal, Shield, Buff, ApplyBurn, Freeze and Stun. Duration, secondary burn power and optional stun chain data are transferred to the runtime combatant.
- Per-instance health snapshots are stored and restored for summoned copies. The legacy starter save remains keyed by starter creature ID.
- Static CI validates the patch script, generated C# syntax, catalog/probability rules and fighter-to-battle source handoff. This is not a Unity Editor compile or Play Mode test.

### Confirmed implemented in the direct Unity source branch

- The five starter ScriptableObject definitions are loaded as an all-or-nothing roster and their authored skills are executed through `ExecuteSignatureSkill`.
- `SkillEffect.Buff` is now part of the direct `SkillDefinition` enum. `BattlePrototype` applies an attack bonus to the selected living ally (or caster), displays the buff duration in combat status, and removes the bonus when the duration expires.
- The direct-source validator now checks that Buff is declared and executed.
- Source branch: `feature/summoners-gameplay-hardening`; commits: `9ab310d601cfdf51b5ebd7c576e46b3439471ec4`, `ed025d057476b0cd27c6c541ce43db5ce445afc4`, `c2319b51a8d298b2379e5d24c50ba9465129379a`.
- GitHub Actions run `52129609025`: static validation **passed**; Android ARM64 and Windows player jobs were **skipped**; no artifacts were produced.

### Still not complete

- The JSON catalog contains **30 draft creatures out of the 1,000 target**. The target distribution (500 Common, 280 Uncommon, 150 Rare, 60 Epic, 10 Legendary) is configured, but the records are not yet present.
- Production portraits, final lore/art pass, and full 1,000-creature asset generation are not complete.
- The direct Unity source branch still loads the five starter ScriptableObject fighters. The 30-record collection/summon runtime currently exists in the generated disposable build path and is not merged into the protected direct-source branch.
- No Unity Editor compile, Play Mode battle test, Android build or device test is claimed.

**Build policy:** keep Android APK generation skipped unless the user explicitly authorizes it. Do not edit `main`.


## Direct-source Buff duration correction — 2026-12-28

The direct Unity starter-skill path now includes `SkillEffect.Buff` and applies an attack bonus to the caster or selected living ally. A follow-up timing review found that decrementing `BuffTurns` at the start of the affected fighter's turn could expire a one-turn buff before that fighter could act.

The direct source now records `BuffAppliedAtTurn` and consumes duration in `EndTurn()`, after the affected fighter has completed a turn later than the application turn. This means a self-applied buff is not consumed by the casting action, a selected ally receives the full configured number of their own turns, and replacing an existing buff removes its previous bonus before applying the replacement. The validator explicitly checks this ordering.

- Source branch: `feature/summoners-gameplay-hardening`
- Fix commit: `b93343e105b03c51a3950e7b9d7f301c9dc44f93`
- Validator commit: `05f9f687baad34fe8ba3fdbcd7bd66ad2cee79a0`
- GitHub Actions run `52130901570`: static validation **passed**; Android ARM64 and Windows player jobs **skipped**; no artifacts produced.

This remains static source validation, not a Unity Editor compile, Play Mode test or device test. No APK was built.
