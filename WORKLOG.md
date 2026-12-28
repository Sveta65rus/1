# GLIKA: SUMMONERS — WORKLOG

## Назначение ветки
Отряд, состав команды и передача принадлежащих игроку бойцов в боевую систему

## Правила
- Unity 6.3 (6000.3.0f1); не изменять main и защищённую исходную папку Unity напрямую.
- Изменения вносить через патчи/временные копии.
- APK запускать только по явной просьбе; готовым считать только проверенный артефакт.
- Перед работой сверять журнал с фактическим состоянием ветки и CI.

## Общий backlog
1. Довести проверки призыва и передачи бойцов в бой.
2. Призыв: портал, анимация раскрытия и появления существа, эффекты по редкости, звук.
3. Полноценные модели существ вместо кубов и шаров.
4. Анимации idle, movement, attack, hit, cast/skill, death/summon.
5. Проверить риги, материалы, Animator Controllers, масштаб и производительность Android.

## Контрольная точка
2026-12-28: изменения призыва/звёздности находятся также в GitLab feature/summoners-progression; Unity compile/runtime ещё не подтверждены. Последний известный GitHub Actions run 52229970021 (ветка claude/review-fixes) был queued после исправления валидатора; перепроверить актуальный статус и наличие APK artifact. Этот журнал не подтверждает, что код уже синхронизирован в эту ветку.


## 2026-12-28 — battle skill validation and six-branch synchronization
- User explicitly authorized necessary Unity source changes and the next APK build; do not request or merge into `main`. Keep six working branches active.
- GitHub `claude/review-fixes`: run 604 (52231196513) passed static validation but Android build stopped before Unity compilation because GameCI semantic versioning detected a dirty worktree. Root cause: `ApplySummonCinematics.py` wrote its insertion into the tracked patch UI file instead of the disposable Unity copy. Corrected the patch to modify only `GLIKA-SUMMONERS-UNITY/Assets/_Project/Scripts/Summoning/CollectionRosterPanel.cs`.
- Run 605 (52232871997) exposed that the runtime panel is installed under `Scripts/Summoning`, not `Scripts/UI`; corrected the target path.
- Run 606 (52232944291): static validation success, but Android job skipped because this commit did not include `[build-apk]`. No APK produced.
- Added catalog skill target-rule enforcement in `ApplySummoningSystem.py`: Heal must use `AllyLowestHpRatio`; Shield/Buff must use `SelfOrAlly`; Damage/ApplyBurn/Freeze/Stun must use `EnemySingle`. Unsupported combinations now fail visibly instead of silently selecting an arbitrary target. Added floating feedback and impact visuals for Shield and Buff.
- Run 607 (52233431268): all static project, generated C# syntax, Unity project, summon catalog and fighter handoff checks passed; Android job skipped (no `[build-apk]` marker). No APK produced.
- Synced the focused skill target-rule changes to GitHub `feature/summoners-parallel-1`, `feature/summoners-parallel-2` and GitLab `feature/summoners-ui`, `feature/summoners-battle`, `feature/summoners-progression` without replacing their branch-specific modules.
- GitLab validation pipelines created: UI 3254312935, battle 3254312990, progression 3254313064; statuses were created/queued at journal update, poll before claiming results.
- Next: verify all three GitLab pipeline results; continue battle execution tests (damage, healing, shield, buff, burn, freeze, stun, cooldown, invalid target and turn handoff); audit InstanceId squad-to-combatant transfer and per-instance stats/health; only then trigger a new Android ARM64 build with `[build-apk]` and preserve the verified APK artifact.
- Unity source and protected source folder remain untouched so far; current Unity changes are applied to disposable CI copies. User has now explicitly allowed direct Unity changes if needed, but `main` remains prohibited.


## 2026-12-28 — six-workspace combat integration update
- Synchronized the current CollectionRosterService, SquadRosterService and CollectionRosterPanel modules from the primary implementation into both GitHub parallel branches. This brings the three-scroll UI, star upgrades, instance-based ownership and squad APIs into alignment with the integration branch.
- GitHub Actions run 632 on feature/summoners-parallel-1: success. Run 633 on feature/summoners-parallel-2: success. Earlier intermediate runs 630/631 were cancelled by subsequent commits; superseded by 632/633.
- GitLab feature/summoners-ui pipeline 3254324496: success after the combat fallback guard; pipeline 3254329264: success after current collection/squad/UI module sync.
- GitLab feature/summoners-battle pipeline 3254324557: success after fallback guard; pipeline 3254329316 was still running after module sync at this journal update.
- GitLab feature/summoners-progression pipeline 3254324635: success after fallback guard. This branch already contained the star-upgrade collection and three-scroll UI modules.
- The three GitLab workspaces now share the current combat patch and the UI/battle branches received current collection/squad/UI modules; progression retains its own progression implementation.
- Current full Android ARM64 candidate is being built on GitHub claude/review-fixes, run 627 (52234135705). Static validation passed; Unity Android job is in runner preparation. No APK artifact is confirmed yet.
- Continue with combat edge-case coverage and inspect actual Unity build result before any completion claim.


## 2026-12-28 — Summon reveal build correction
- Synced `GLIKA-SUMMONERS-PATCHES/ApplySummonCinematics.py` from the primary branch. Removed `AudioSource`/`AudioClip` references because the Unity project does not enable `UnityEngine.AudioModule`; the visual summon portal remains, but this overlay is now silent.
- GitHub Actions run #627 failed at Unity C# compilation for the missing Audio module; no APK was produced. Diagnostic artifact ID: `18024319688`.
- Corrected Android build rerun is queued on `claude/review-fixes` as run #639 (`52241230259`).
- `main` remains untouched. Next: verify run #639, then address whole-squad validation and battle ability execution checks.


## 2026-12-28 — signature skill validation and cooldown enforcement
- `TryGetCreatureSkillData` now rejects unknown effect/target pairs, invalid power/cooldown/duration/secondary damage, invalid chain ratio, and missing burn/control duration data.
- Generated combat skill dispatch blocks use while cooldown remains and reports remaining turns; cooldown comes from the creature's catalog skill after a successful cast.
- Per-instance star stat multiplier is present in this branch's combat roster generation and scales HP/Attack/Defense; verified source uses `instanceId` as its lookup key.
- Static source review only. Unity compilation, in-game HUD rendering, runtime skill behavior, Android build, and device testing are not confirmed. No APK built; `main` untouched.


## 2026-12-28 — signature skill validation and cooldown guard
- Signature skill catalog parsing now rejects unsupported effect/target combinations and invalid numeric values (non-finite power/chain ratio, invalid cooldown/duration/secondary power); duration-based control effects require a positive duration.
- Generated combat dispatch now blocks reuse while the active combatant cooldown is positive and logs remaining turns.
- Per-instance star multiplier is already present in this branch's roster handoff and scales HP, Attack, and Defense before CreatureSpec creation.
- Static source checks only. Unity C# compilation, in-editor UI, combat runtime, Android build, and device testing remain unverified. No APK built; main untouched.


## 2026-12-28 — AbilityDefinition integration audit
- Inspected the battle generator, draft creature catalog, collection service, collection UI, and existing skill-effect audit.
- Confirmed the current collection combat handoff passes catalog Signature Skill scalar fields; it does not pass CreatureDefinition.Abilities or CreatureDefinition.Passive into the generated combatant.
- Confirmed the mirrored 30-creature catalog is explicitly marked prototype-data-draft-not-integrated and has signatureSkill data but no abilities[] / EffectEntry[] data.
- The current mirror does not contain the protected Unity source files required to implement and compile the generic AbilityDefinition executor. Added Battle/ABILITY_DEFINITION_HANDOFF.md to document the exact blocker and safe implementation sequence.
- No speculative C# executor was added. Unity compilation, effect runtime tests, passive triggers, UI cooldown display, Android build and device tests remain unverified. No APK built; main untouched.


## 2026-12-28 — AbilityDefinition increment 1
- Reviewed the user-supplied Scripts.rar Unity source archive and identified the exact handoff gap: RosterController omitted CreatureDefinition when constructing CreatureSpec.
- Prepared GLIKA_SUMMONERS_AbilityDefinition_Increment1.zip with CreatureDefinition propagation, Active AbilityDefinition execution for Damage/Heal/Shield/Buff/Debuff/Cleanse, explicit target resolution, ally target selection, cooldown label, timed stat modifiers, static audit and implementation notes.
- Static audit passed 17/17; C# delimiter scan passed. No Unity compiler/runtime tests were available, so compile/gameplay status remains unverified.
- PassiveDefinition is carried but not executed (no trigger contract); Summon and nonzero mana cost fail closed; only first Active ability selected; legacy skill path remains fallback.
- Patch archive is not yet applied to the protected Unity project or committed as Unity source into the remote branches. No APK; main untouched.


## 2026-12-28 — continuation audit after chat handoff
- Re-opened the live repository source at this branch HEAD before continuing. The tracked Unity `CreatureDefinition.cs` currently exposes `SignatureSkill` but does not declare `Abilities` or `Passive`; tracked `BattlePrototype.cs` still dispatches the legacy `SignatureSkill` path. Therefore the separately prepared AbilityDefinition increment is not present in this repository source and must not be described as integrated.
- The previous 17/17 audit belongs to the extracted standalone Scripts archive, not this tracked Unity project. It is not evidence of compilation or runtime behavior here.
- Latest run #660 (commit `3a8779c80ce194888cfae7513b55d68d0ded30d7`) completed successfully for static validation. It did not run the Android job; no APK artifact was produced and no Unity Editor/gameplay test is established by this run.
- GitLab repository discovery found `glika-group/glikavpn` archived with only `glika-foundation`, and `glika-group/glikavpn1` with `main`, `feature/glika-summoners`, and `feature/glika-summoners-unity`. The expected GitLab branches `feature/summoners-ui`, `feature/summoners-battle`, and `feature/summoners-progression` are not present in either accessible project; no GitLab branch was modified.
- Next safe implementation step: reconcile the actual standalone Unity Scripts source/AbilityDefinition increment with the tracked disposable-copy patch pipeline, then add integration and compile-level checks. Do not copy unverified code into the protected source tree. No APK; `main` untouched.


## 2026-12-28 — signature-skill correctness increment
- Added `SkillEffect.Cleanse` to the tracked `SkillDefinition` enum and wired it into `BattlePrototype.ExecuteSignatureSkill`.
- Cleanse selects the currently selected living ally when one is selected; otherwise it cleanses the caster. It removes Burn, Stun, and Freeze, but does not remove Shield or positive state. If there is nothing to cleanse, the skill returns false and does not spend the cooldown or turn.
- Corrected control-effect combat log text: Freeze/Stun now report the configured applied duration (singular/plural), rather than always claiming one turn.
- Changes committed to this branch's tracked Unity source. Latest push CI for the resulting head commit passed static validation; Windows Player and Android APK jobs remain skipped by workflow configuration. No Unity Editor compile or live battle test has been performed. No APK; main untouched.


## 2026-12-28 — synced Unity compiler corrections
- Synced the verified source-patch fixes from claude/review-fixes: HashSet import, supported scroll guard, summon cinematic class-name alignment, and GameObject transform access corrections.
- Static validation must be rerun on this branch. No Unity compile or APK result is claimed here; main untouched.


## 2026-12-28 — Unity compile-only verification
- Fixed the remaining CS0177 definite-assignment error in generated SummonService by splitting empty-scroll validation from EnsureLoaded(out error).
- Unity 6.3 Editor compile-only job passed on claude/review-fixes: Assembly-CSharp.dll and Assembly-CSharp-Editor.dll compiled; 0 C# errors. The log contains 20 CS0618 warning occurrences (five distinct obsolete Unity API calls), no compiler errors.
- The compile-only workflow built no player and no APK. Android ARM64 APK job was skipped.
- Static project validation passed on claude/review-fixes, feature/summoners-parallel-1 and feature/summoners-parallel-2. The core patch scripts, SquadRosterService source and workflow file were checked and are identical across all three branches.
- This compile result validates the synced source-patch set on the integration branch; the parallel branches were statically validated, not independently Unity-compiled. PlayMode tests remain outstanding. main untouched.
