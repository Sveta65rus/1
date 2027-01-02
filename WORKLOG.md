# GLIKA: SUMMONERS — WORKLOG

## Branch
GitHub: `work/ui-responsive-increment13`

## Safety and workflow
- Unity 6.3 (6000.3.0f1).
- Do not modify `main`.
- Do not edit `НЕ ТРОГАТЬ/GLIKA-SUMMONERS-UNITY` directly. Apply scripts only to disposable CI copies.
- A successful static validation is not a Unity Editor compile, play-mode test, or APK.
- Never mark an APK complete without a verified artifact.

## 2026-12-28 — summon presentation stage
- Added `GLIKA-SUMMONERS-PATCHES/ApplySummonCinematics.py`.
- It patches the disposable Unity copy to install `Assets/_Project/Scripts/Summoning/GlikaSummonCinematicOverlay.cs`.
- Overlay is invoked only after the summon reward service reports a successful claim; it creates a rarity-colored rotating portal reveal and a synthesized portal tone.
- Added the patch to both static validation and Android build patch sequences in `.github/workflows/glika-summoners-gameci.yml`.
- Fixed collection UI's basic summon button field mismatch.
- Wired BASIC / RARE / LEGEND buttons to actual buttons and inventory quantities; previous code declared rare/legend buttons but did not instantiate or update them.

## CI runs
- 52230498921 (run 592): failed at catalog validator; stale validator expected explicit rare inventory key literals in generic-scroll UI.
- 52230555817 (run 593): failed at catalog validator; it then exposed a second UI mismatch (rare button interactable token).
- 52230625401 (run 594): failed at catalog validator; it exposed missing rare/legend button construction and inventory state wiring.
- 52230701415 (run 595): queued after UI wiring fix; pending at last check.
- Earlier static-only success 52230207985 (run 590) was on feature/summoners-parallel-2, not this branch.
- No Unity Editor compile/play-mode result and no verified APK yet.

## Visual asset status
- Character asset folder currently contains only `.gitkeep`; no imported production character meshes/rigs/animations are present.
- `GuardianVisualFactory.cs` still constructs temporary characters from Unity primitives. The character-model replacement is NOT complete.
- Next: run and inspect run 595; add explicit cinematic checks; then design/import or generate real mesh/rigged creature assets and connect idle/move/attack/hit/cast/summon/death animation states.

## 2026-12-28 — procedural creature mesh and animation stage
- Added `GLIKA-SUMMONERS-PATCHES/ApplyProceduralCreatureModels.py`.
- It replaces the primitive-based `GuardianVisualFactory.cs` in the disposable Unity copy with low-poly mesh geometry (ellipsoid body parts and tapered crystal/horn meshes), retaining compatibility names such as `Torso`, `Chest`, `Head`, `Shoulder_L`, `Shoulder_R` used by existing combat code.
- Added `GuardianProceduralAnimator.cs`: articulated arm/leg/head/tail idle motion, summon scale-in, attack and hit reactions.
- Hooks `TriggerAttack` and `TriggerHit` into the already patched `AnimateStrike` implementation from `ApplyRuntimeFixes.py`.
- Uses the preflight-created `Resources/GLIKA_RuntimeLit.mat` and `MaterialPropertyBlock` (no per-part material instances or runtime Shader.Find).
- Fixed mesh triangle winding and preserved enemy-facing rotation during hit animation.
- First integration attempt run 599 failed because the patch expected an older AnimateStrike anchor; corrected to match ApplyRuntimeFixes' current startRotation implementation.
- Run 600 was cancelled by the subsequent commit. Run 601 (52231072885) validates the corrected patch; status pending at log update.
- This is procedural low-poly mesh geometry and transform-rig animation, not imported artist-authored skinned meshes or motion-capture clips. Do not describe it as such.
- Next: inspect run 601 logs; fix every failing check; then run Unity Editor batch compile/play-mode or Android build only when explicitly authorized. Inspect runtime scale, mesh winding, material color property behavior, enemy facing, hit areas and mobile performance.

- Run 601 (52231072885): failed because the strike-hook patch anchor did not match the upstream `ApplyRuntimeFixes.py` version; changed the insertion to a unique `Vector3 start = attacker.localPosition;` anchor.
- Run 602 (52231105754): repeated the same failure because the earlier journal commit started against the old patch revision; superseded by run 603.
- Run 603 (52231136943), commit `3a599e658133c4ec04a17a8a744e637cd0d0dd90`: **success**. Runtime patch sequence, generated C# syntax parse, Unity project validation, summon/catalog validation and fighter-to-battle handoff all passed. APK job was skipped because this commit did not carry the `[build-apk]` trigger.
- Procedural mesh replacement is now statically validated; Unity Editor compilation and device rendering remain unverified. Next check is an actual Unity Android build to catch compiler/import/material/runtime integration issues.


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

- Run 607 (52233431268): all static checks passed after catalog target-rule enforcement; APK job skipped because no build marker.
- Run 613 failed at Python syntax validation because the new StartRound safety-guard comment was accidentally written with a C# comment marker in a Python script; corrected.
- Run 616 passed Python syntax but generated-C# validation found the StartRound insertion anchor used a literal backslash-n rather than a newline; corrected.
- Run 619 passed patch application, C# syntax parse and Unity project validation (170 checks); catalog validator then flagged its outdated expectation that fallback must be unconditional. Updated the assertion to require fallback only when no assigned squad exists.
- Run 622 (52233995043): static validation success after validator update; Android job skipped because no build marker.
- Invalid assigned squad handling: BuildCombatants now distinguishes an empty squad from an assigned-but-invalid squad. Legacy starter fallback is permitted only when no custom squad slots are assigned. StartRound now aborts safely and returns to stage selection if either side has zero combatants, instead of incorrectly resolving an empty team as defeat/victory.
- Synced squad fallback guard and StartRound safety injection to GitHub parallel-1/parallel-2 and GitLab UI/battle/progression. Synced the matching generic-scroll validator to GitHub parallel branches.
- GitLab pipelines 3254312935/3254312990/3254313064 passed before the latest safety guard. Fresh post-guard pipelines 3254324496/3254324557/3254324635 are pending at the time of this entry.
- Next APK candidate is now authorized: run full Unity 6.3 Android ARM64 build. Do not mark complete unless APK artifact upload and download/verification succeed.


## 2026-12-28 — Android build #627 diagnosis and correction
- Unity license validation succeeded; the failure was C# compilation, not licensing or runner capacity.
- Root cause: `GlikaSummonCinematicOverlay.cs` referenced `UnityEngine.AudioModule` types (`AudioSource`, `AudioClip`) while the project does not enable the built-in Audio module.
- Corrected `GLIKA-SUMMONERS-PATCHES/ApplySummonCinematics.py`: removed optional synthesized portal audio and retained the visual rarity-aware summon reveal, avoiding a new package/module dependency.
- Synchronized the corrected cinematic patch into all six active branches: `claude/review-fixes`, `feature/summoners-parallel-1`, `feature/summoners-parallel-2`, `feature/summoners-ui`, `feature/summoners-battle`, `feature/summoners-progression`.
- Run #627 (`52234135705`) failed during Unity script compilation; no APK artifact was produced. Diagnostic artifact `GLIKA-SUMMONERS-Android-Diagnostics` was uploaded (artifact ID `18024319688`).
- Next: rerun static validation and Unity Android build with this correction; then continue whole-squad validity guard and combat skill tests.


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


## 2026-12-28 — Unity compiler-error audit and patch correction
- Inspected failed Android run 639 (52241230259) logs. Unity Personal licensing succeeded; the failure was C# compilation, not licensing or runner capacity.
- Exact compiler errors: missing HashSet import in SquadRosterService.cs; unresolved IsSupportedSummonScroll in generated SummonService.cs; cinematic call used SummonCinematicOverlay while the generated class is GlikaSummonCinematicOverlay; and two GameObject visual variables were accessed as if they were Transform (shard.position/localScale/rotation and crystal.position/rotation/localScale).
- Corrected the source patch scripts: added using System.Collections.Generic, added the supported-scroll guard to the generated SummonService, aligned the cinematic type name, and routed GameObject transform operations through .transform.
- Run 639 static validation succeeded but Android Unity compilation failed; no APK artifact exists. The diagnostics artifact was uploaded (ID 18029280568).
- Next: sync these fixes to both GitHub parallel branches, rerun static validation only (no APK), then use a compile-only Unity check if available. main untouched.


## 2026-12-28 — Unity compile-only verification
- Fixed the remaining CS0177 definite-assignment error in generated SummonService by splitting empty-scroll validation from EnsureLoaded(out error).
- Unity 6.3 Editor compile-only job passed on claude/review-fixes: Assembly-CSharp.dll and Assembly-CSharp-Editor.dll compiled; 0 C# errors. The log contains 20 CS0618 warning occurrences (five distinct obsolete Unity API calls), no compiler errors.
- The compile-only workflow built no player and no APK. Android ARM64 APK job was skipped.
- Static project validation passed on claude/review-fixes, feature/summoners-parallel-1 and feature/summoners-parallel-2. The core patch scripts, SquadRosterService source and workflow file were checked and are identical across all three branches.
- This compile result validates the synced source-patch set on the integration branch; the parallel branches were statically validated, not independently Unity-compiled. PlayMode tests remain outstanding. main untouched.


## 2026-12-28 — owner creature pictures (Claude)
- The other assistant was stopped by the owner; `claude/review-fixes` is the working branch. Other branches were left as they are.
- Added `GLIKA-SUMMONERS-PATCHES/Art/` (43 pictures cut from the owner's sheets) and `ApplyCreatureArt.py`, run last in every job.
- Battle: each creature, enemy and boss stands as a framed card facing the camera. Bestiary: picture in preview and list, dimmed when locked. The 3D preview inside the UI canvas is replaced.
- Local static checks passed. Unity compile and APK come from CI; not tested on a device.
- Replaced 20 of the 43 pictures with the owner's new 512×512 art: 3 bosses, 5 enemies, 5 starter guardians, 7 rare collection creatures. Triggered a new APK build.
- Fixed invisible creatures: `AnimateIdle` captured the 2 % summon scale and held it every frame. Lanes now zigzag so the cards do not overlap. Checked from a screen recording and a projection mock-up, not yet in a running build.
- Creatures are now cut-out sprites (background removed with rembg) instead of framed square cards; enemies are mirrored. 13 battle pictures cut cleanly; the small old sheet crops and two golems have soft round edges.
- Summoning was unreachable (scrolls never granted). Added ApplySummonAccess.py: starter and stage-clear scrolls, menu button, larger Russian summon buttons.
- Added ApplyMenuArt.py + MenuArt/: temple backdrop in menu and battle, shop as five picture cards, battle log moved to the top left, Russian starter message. IGNIS and FROST recut with soft edges. Checked statically only.
- Fixed the empty summon screen: CollectionRosterPanel kept the Transform destroyed by AddComponent<RectTransform>(), so its controls were created outside the canvas. Captions in Russian, overlapping controls moved apart. Checked statically only.
- Five painted arenas (by region and boss) replace the flat floor; camera 34->31; new cut-outs for Brann, Iven, Alden, Varka, Elowen. Checked statically only.
- Russian names for skills, rarities, classes, factions, the creature card and battle messages. The published APK is re-signed with a permanent key kept outside the repository.
- After the phone video: bigger fighters and closer camera, rune pads hidden, log/hint readable and clear of the fighters, summon list rows had zero height (fixed), larger fonts, hero picture in the summon reveal, a few English messages. Checked statically only.
- New menu, battle bar, shop (guardian tabs, price buttons) and hero screen in GLIKA-SUMMONERS-PATCHES/Redesign (ApplyUiRedesign.py), following mock-ups the owner approved. Removed sort/new/duplicates/favourite filters. Not yet compiled by Unity at commit time.
- From phone screenshots: shop can equip every owned hero (scrollable strip), leftover CLOSE CODEX button hidden, battle log stays in its box, hint moved up, health bars in front of the sprites, names raised.
- Hit and skill effects rebuilt from soft glowing sprites (FxArt/, Redesign/GlikaFx.cs, BattlePrototype.Fx.cs); old sphere/cube effects removed, target marker is a glow ring. Not yet seen on a device.
- Hero and enemy names are shown in Russian (menu title, hero cards, detail panel, shop tabs, battle turn and summon reveal); internal ids unchanged. Static checks passed (171).


## 2026-12-30 — Increment13: activate the approved UI redesign in CI
- Confirmed the canonical development source from the GitLab workspace README: GitHub `Sveta65rus/1`, integration base `claude/review-fixes`; `main` remains untouched.
- Created isolated branch `work/ui-responsive-increment13` from `claude/review-fixes`.
- Found that `ApplyUiRedesign.py` is already invoked at the end of `ApplyMenuArt.py`, which is itself invoked by `ApplyCreatureArt.py`. The CI workflow did not explicitly document or assert the installed UI outputs.
- Added `ApplyUiRedesign.py` to Python syntax validation and added static checks for the generated shared UI, battle layout, collection panel and FX files plus LayoutUi/UpdateUi methods.
- Initial workflow run 921 exposed a duplicate invocation: an extra explicit call after `ApplyCreatureArt.py` ran the redesign a second time and failed its one-time class anchor (the first nested invocation had already changed the class to partial). Removed all four duplicate explicit calls; keep the single nested invocation through ApplyMenuArt.
- Workflow commit `a6242f73c31bca5b595d8a23092b50a70b8ce2ea` failed for that duplicate invocation. Correction commit: `a19e34e17a45135bd8ee35a757bb6f11abe73516`.
- Next: verify a fresh CI run on the corrected commit; if static validation passes, inspect Unity compile on the integration branch separately. No APK build was triggered. No changes to `main` or protected Unity source.


## 2026-12-30 — Increment13 responsive canvas correction
- Unity 6.3 C# compile run #924 (run ID 52735049866, commit e0715998ca80a320af012e84c873ab7659e97cca): **success**. Static project validation: **success**. No player/APK build; PlayMode job skipped.
- Reviewed approved UI sources under `GLIKA-SUMMONERS-PATCHES/Redesign`. Shared layout coordinates are 1920 × 886, while the generated CanvasScaler still used a 1920 × 1080 reference resolution. This mismatch could distort the intended layout across device aspect ratios.
- Updated `ApplyUiRedesign.py` to configure CanvasScaler from `GlikaUi.Width` / `GlikaUi.Height` and use `CanvasScaler.ScreenMatchMode.Expand`.
- Change committed on `work/ui-responsive-increment13`: `979c89535591a331e45750fc036d52bac50be1b2`.
- Follow-up CI run for this commit was not yet visible when this entry was written. Do not claim the responsive correction has passed Unity compile until its CI run completes. No device visual test performed. Protected Unity source and `main` remain untouched.
- Next: verify CI for the responsive-canvas commit; if successful, enable a PlayMode smoke test only where the repository has a CI-capable Unity headless entitlement, then continue auditing menu/shop/hero layout clipping and navigation.


## 2027-01-01 — canonical baseline and six-workstream control
- Revalidated GitHub repository `Sveta65rus/1` and active integration branch `work/ui-responsive-increment13`. Earlier note references to `claude/review-fixes` are historical; do not switch back without a new instruction.
- The three GitHub project areas are `Battle/`, `GLIKA-SUMMONERS-PATCHES/`, and protected read-only `НЕ ТРОГАТЬ/GLIKA-SUMMONERS-UNITY/`. Runtime modifications remain patch-driven into a disposable CI copy; the protected Unity folder is a read-only reference.
- Located the three GitLab workstreams in private project `glika-group/project-1`: `feature/summoners-battle`, `feature/summoners-progression`, and `feature/summoners-ui`. They are partial workstream mirrors, not a complete Unity checkout. Their `.gitlab-ci.yml` runs `validate_gitlab_mirror.py` for these branches.
- Verified `glika-group/project-2` is empty (no branches/repository tree) and `glika-group/glikavpn1` is a GLIKAVPN Android workspace (app/family/kids folders), not the SUMMONERS project. Do not treat either as a SUMMONERS source or modify them.
- Updated `NOTES-FOR-CHATGPT.md` with the current branch, three GitHub areas, three GitLab branches, protected areas, and cross-sync rules.
- Added the technical audit and opening chapter scenario documents on the GitHub working branch: `GLIKA-SUMMONERS-PATCHES/PROJECT_AUDIT_2027-01-01.md` and `GLIKA-SUMMONERS-PATCHES/STORY_CHAPTER_01_AWAKENING.md`.
- GitHub Actions run #1276 for the story specification commit: Static project validation **success**; Unity C# compile-only job was still in progress at last poll; Windows player skipped; no APK build requested or produced.
- Pinned baseline branch has now been created from the latest notes commit; see the following entry. Add this control note to all three GitLab workstream branches without touching protected `main`. Resume code work with the battle/ability runtime integration and keep the story chapter spec as the next campaign milestone.


## 2027-01-01 — pinned baseline and GitLab journal sync
- Created immutable GitHub reference branch `baseline/glika-summoners-2027-01-01` at commit `33b2ed83da2ec1c0fda288bab0fd7c9d85cc9807`. The branch is a snapshot, not a development branch.
- Updated the GitHub assistant notes with the exact baseline SHA and current CI status.
- Updated `WORKLOG.md` on all three GitLab workstream branches in private project `glika-group/project-1`: `feature/summoners-battle`, `feature/summoners-progression`, `feature/summoners-ui`.
- New GitLab pipelines triggered by the journal commits: battle `3270629678`, progression `3270629737`, UI `3270629793`; all were running at last poll.
- GitHub Actions run #1276: static validation success; Unity C# compile, Android, and PlayMode jobs were cancelled by later pushes. Do not claim run #1276 compile success. Previous confirmed Unity C# compile success remains run #1274 on code commit `d14c4076`.
- Continue from `work/ui-responsive-increment13`; do not change GitHub or GitLab `main`, do not edit the protected Unity source folder, do not build APK unless explicitly requested.


## 2027-01-01 — Chapter 1 story implementation validated and synchronized
- GitHub working branch: work/ui-responsive-increment13. Story implementation commit: a40e507c365c89a8fe368d7fb8747b8b15748e0a.
- Added GLIKA-SUMMONERS-PATCHES/Data/StoryChapter01.v1.json (six Russian story events), ApplyStorySystem.py, validate_story_system.py, and integrated the installer after the ability-system installer in ApplyCreatureArt.py.
- Added Battle/STORY_SYSTEM_HANDOFF.md. Updated .github/workflows/glika-summoners-gameci.yml to syntax-check the story patch and validator and run the story data validator.
- Initial CI run #1287 failed because ApplyRuntimeFixes localizes the BATTLE COMPLETE label before the story patch runs. Fixed the anchor to accept both localized and original forms; this is covered by commit a40e507c.
- GitHub Actions run #1288: Static project validation SUCCESS; Unity C# compile-only SUCCESS. PlayMode skipped; Android APK skipped because not requested; Windows player intentionally disabled.
- Synced shared story patch, validator and catalog plus branch-specific documentation into all three GitLab workstreams:
  - feature/summoners-battle commit 486f5f77; pipeline 3270644660 SUCCESS.
  - feature/summoners-progression commit cdfa2797; pipeline 3270644744 SUCCESS.
  - feature/summoners-ui commit b8b44857; pipeline 3270644815 SUCCESS.
- No changes to GitHub/GitLab main, no edits to protected Unity source, no APK built.
- Next: visual interaction test of the story overlay, then connect PassiveEventBus to real battle lifecycle events. Keep the current baseline branch immutable.


## 2027-01-01 — Increment: responsive Chapter 1 story overlay
- Audited the story presenter against the actual battle UI canvas and Safe Area setup. The original 1180 × 560 fixed dialog card could exceed portrait safe-area width.
- Implemented Safe Area-aware card sizing, dynamic text and button geometry, best-fit text and a layout refresh when the parent rect changes (including orientation changes).
- Extended validate_story_system.py to require the responsive code paths.
- GitHub commits on work/ui-responsive-increment13: patch 7f736dbba6ace7af8884cd62d552c1fdd8e78993; validator 36233f02023448d58b7321ca9e8470385030d792.
- Source-level battle-flow check: pre-battle dialogue runs before combatants are built; post-victory dialogue runs after pause/actions are disabled and hides Continue until the callback. Overlay raycast blocks underlying taps. No gameplay or campaign-save code was changed.
- CI pending at log time. Unity PlayMode/device rendering remain unverified; APK was not built. Protected Unity folder, baseline and main untouched.
- Next: verify GitHub CI, synchronize shared files into the three GitLab workstreams, then connect PassiveEventBus to real battle events.


## 2027-01-01 — responsive story CI verified; passive runtime audit
- Audited the story presenter, campaign battle-flow insertion points and current ability/passive templates.
- GitHub run #1294 (`53104738621`) on commit `8064385a26cf8b0d33b66fe7032daebedb865812`: static validation SUCCESS; Unity C# compile-only SUCCESS; PlayMode, Android APK and Windows player SKIPPED. No APK was built.
- GitLab responsive story patch sync passed on all three branches: Battle pipeline `3270679930`, Progression `3270680286`, UI `3270680414`.
- Added `Battle/PASSIVE_RUNTIME_AUDIT_2027-01-01.md`. Confirmed PassiveEventBus is not connected to battle publishers; no passive definitions are authored in the current catalog; validator forces passive arrays to remain empty; no runtime loader/registration consumes passives.
- No gameplay code, active skills, rewards, campaign saves or protected Unity source changed in this audit stage.
- Next: implement passive catalog schema/loading, per-combatant registration and battle lifecycle event publication with tests. Keep effects/data explicit and preserve current active-skill compatibility.


## 2027-01-01 — Increment: catalog-backed passive battle lifecycle
- Added a safe named-enum factory to PassiveDefinition and a new patch script ApplyPassiveBattleIntegration.py.
- Patch loads the migrated schema-v2 resource, registers configured passives per combatant, resets the bus for each battle/replay, and wires all ten triggers: BattleStart, TurnStart, BeforeAttack, AfterAttack, BeforeDamage, AfterDamage, AfterHeal, AllyDeath, EnemyDeath, TurnEnd.
- Hooked central damage and burn tick paths; inserted AfterHeal notifications after the existing player, enemy and boss regeneration paths. Internal cooldowns decrement at the owner's TurnStart. Death triggers are once per combatant; nested event recursion is blocked while passive-caused deaths are drained after the dispatch.
- Team-relative effect checks allow both player-side and enemy-side owners. Factory restricts runtime to single-target Damage/Heal/Shield/BuffAttack/ApplyBurn/Freeze/Stun/Cleanse. Unsupported DebuffAttack, Summon and area rules fail closed.
- Updated ability validator, CI py_compile list and all four Unity patch sequences (integration runs after ApplyAutoBattle). Updated README and battle handoff.
- Current 30 creature records still have empty passives arrays; this is runtime wiring, not a populated/balanced passive roster.
- GitHub implementation commits: factory 1f6f65b7cd5550f54cd0b5ad01f6dc7e46f98c5f; patch 87d85cd8dba2054e9d0be846fc8688798a3c7fcc and fix 47b9645b22de9859b12ac3985f33b9ae48c78c5a; validator f6412acc219c055ea19f1066918b9f71a413fe35; workflow f51419d988f81d7a767fcd7d9700263a1718d12b; docs 9d2227228f65a49bd03511ae353cd200ac286aef and 5e93bb418b375de884bcc7cb1ce907b67d85fb76.
- CI pending. No PlayMode/device verification and no APK/player build. Protected source, baseline and main untouched.
- Next: run static validation and Unity C# compile, then synchronize all three GitLab branches.


## 2027-01-01 — passive catalog validator correction
- Reviewed the current passive integration after GitHub Actions run #1318. The runtime patch loads v2 catalog passives, registers owner-scoped state, publishes the ten lifecycle triggers and bounds nested dispatch; the current 30-creature catalog still intentionally contains no authored passive definitions.
- Found a forward-compatibility defect in `validate_ability_system.py`: migration validation required every `passives` array to be empty, which would reject the first legitimate authored passive even though the migration preserves the array and the runtime supports validated definitions.
- Replaced the empty-array assertion with source-to-migrated preservation validation; added a synthetic non-empty passive migration probe, global passive-ID uniqueness, trigger/effect/target validation and numeric/range/duration checks.
- GitHub commit: `5cc24e269b0e3bce2e6c99ff35b411c9136d884f`. Static CI was triggered by this commit; record the actual run result after completion.
- No passive definitions were added to the 30 creature records; no balance choices were invented. Active signature skills and legacy compatibility remain unchanged.
- This is validator coverage only. No Unity runtime/PlayMode/device test, no APK/player build. Protected Unity source, baseline branch and both main branches remain untouched.
- Next: verify static + Unity compile CI for this validator change; then sync the corrected validator and updated audit/worklog to the three GitLab workstreams, preserving branch-specific files.


## 2027-01-01 — Increment: passive battle event runtime verified
- Added catalog-driven passive loading and per-combatant registration, with owner-scoped dispatch for BattleStart, TurnStart, BeforeAttack, AfterAttack, BeforeDamage, AfterDamage, AfterHeal, AllyDeath, EnemyDeath and TurnEnd.
- `PassiveDefinition.TryCreateFromCatalog` validates named enum values and rejects unsupported effects/targets. Runtime supports bounded single-target Damage/Heal/Shield/BuffAttack/ApplyBurn/Freeze/Stun/Cleanse. Passive dispatch is non-reentrant; death events are drained and de-duplicated.
- Current 30-creature catalog retains empty passive arrays. Runtime support is implemented, but no creature passives are currently active.
- GitHub Actions #1318: static validation SUCCESS; Unity C# compile SUCCESS on disposable Unity 6.3 copy. Windows Player, PlayMode and Android APK all SKIPPED. No APK/player build; no on-device test claim.
- GitLab pipelines SUCCESS: Battle 3270736277 (commit 3d28a063), Progression 3270736335 (commit 189f2b20), UI 3270736490 (commit 08cdecb9). Python syntax, story+creature JSON, ability/passive validator and mirror validator all passed.
- GitLab generator mirror validator now tests the current exact behaviour for star scaling and invalid-squad rejection rather than requiring obsolete string spellings.
- Protected Unity source remains read-only. No `main`, baseline, campaign save, reward or balance changes.
- Next: author focused PlayMode coverage before adding any actual passive definitions; keep `passives[]` empty until the passive roster and balance rules are approved.


## 2027-01-01 — passive chance boundary fix
- Source audit found an edge case in `PassiveEventBus.Publish`: `UnityEngine.Random.value` can return zero, so a passive with `chance = 0` could activate once in an extreme boundary case.
- Updated `Abilities/PassiveEventBus.cs` to explicitly reject `Chance <= 0` while retaining guaranteed activation at `Chance = 1`.
- Updated `validate_ability_system.py` to require this boundary guard.
- Commits: bus `8404318f75a839627d7ab72821292153d9695cc3`; validator `4b3727a4869f919bfe6f715932413b837e741d5b`.
- CI for this increment is pending. No actual creature passive definitions added. No PlayMode/device tests; no APK/player build. Protected Unity source, baseline and main remain untouched.


## 2027-01-01 — Increment: passive test suite preparation and CI compile confirmation
- Rechecked the latest GitHub Actions run #1326 (ID `53107794580`, attempt 2) on `work/ui-responsive-increment13`, commit `1d3611d5c2f9ac3ecc404438144e0ef827195867`. Static project validation: SUCCESS. Unity C# compile-only: SUCCESS (Unity Editor, disposable project copy). The cancelled first compile attempt was retried as a single job; the second attempt completed.
- Windows x64 player: SKIPPED. Unity PlayMode: SKIPPED. Android ARM64 APK: SKIPPED. No APK or player artifact produced.
- Passive runtime PlayMode suite is generated by `ApplyPassiveBattleIntegration.py` in the disposable copy. Eight tests cover ten trigger policies, owner filtering, duplicate registration, internal cooldown, deterministic chance 0/1 and intermediate value, activation cap, target resolver fallbacks, death de-duplication and fail-closed factory validation. Tests are authored/compiled but not executed because the PlayMode job is skipped.
- GitLab mirror pipelines: Battle `3270754335` SUCCESS (SHA `be9af4df117a8842bab229d1cd13d141359878e8`); Progression `3270754410` SUCCESS (SHA `2bb760db6220905a1b442f272c2a73c52b81ffa5`); UI `3270754469` SUCCESS (SHA `10e9b87d4bb77fa397740cc0a633a643452ac6d2`).
- No passive definitions were added to the 30-creature catalog; no balance, campaign-save, reward or progression data changed. Protected Unity source, baseline and GitHub/GitLab main remain untouched.
- Next: add coverage for per-owner isolation when two owners share a passive ID and for failed effect application not consuming cooldown/activation count; audit passive death/burn event ordering. Do not claim runtime behavior until PlayMode/device tests actually execute.


## 2027-01-01 — passive runtime regression coverage increment
- Added two generated PlayMode regression tests to ApplyPassiveBattleIntegration.py: independent cooldown/activation state for two owners sharing the same passive ID, and failed TryApply must not consume activation count or internal cooldown. RecordingContext now supports a configurable apply result.
- validate_ability_system.py now requires both test names and the failure-path harness markers. The live 30-creature catalog remains unchanged with empty passives[]; no passive design or balance was invented.
- GitHub Actions run #1335 (run ID 53123456401) failed at the Python py_compile step on the first attempt because the inserted C# string literal BattleStart was not escaped inside the Python generator. The quoting was corrected in commit fa4d3ff441183c0c86c29d284a6d87a61575a0ec; the generator has an explanatory regression-coverage comment (ce5b6758ef884887dd64f67cb4209ed9780e8ae3), and validator harness assertions were added in 4985d84f5446fe3818d7255dde9f7d09add18b6b.
- GitLab mirrors were updated on all three working branches. Pipelines 3271000946 (Battle, SHA 7c5394d24004c5d6e93e78ccac63a35bdc003ad1), 3271001024 (Progression, SHA 5b4c3e7d12354a5df6ed3ed730f470b320553ff1), and 3271001084 (UI, SHA 7d5b1e8e29f714583fb2ceed31b93ae72dad93ae) all SUCCESS. Job traces confirm Python py_compile, validate_ability_system.py, validate_gitlab_mirror.py and validate_story_system.py passed. These are static mirror checks only; no Unity compile or PlayMode execution was performed by GitLab.
- The GitHub Unity compile success from run #1333 predates these regression-test edits. A fresh GitHub Unity compile for the corrected generator/test source is not yet confirmed. PlayMode remains SKIPPED; the two new tests are authored, not executed. No APK/player build.
- Next: obtain a fresh GitHub static + Unity compile result for the corrected commit; then enable/execute PlayMode tests when a supported Unity license/runner is available. Continue review of damage/burn/death event ordering without changing semantics until tested.
- Protected Unity source, baseline branch and main remain untouched. No catalog passive entries, progression data or balance values changed.


## 2027-01-01 — GitLab regression-check rerun
- After mirroring the final validator assertions and worklog entries, all three GitLab branch pipelines passed again: Battle #3271004172 (commit 01fc97cbcf3f23eb7619d60f7afd2c06eb690086), Progression #3271004212 (commit 82f01fe912ff487d6dfce7dd34e053192ac71a6a), UI #3271004271 (commit 9ba9f2d0ce614f1d3b62d75e875c3c2a325748d4).
- Job traces explicitly confirm Python py_compile, ability validator PASS, mirror validator PASS and job success on all three branches. These checks validate Python/static mirror files only; they do not compile generated Unity C# or execute PlayMode.
- GitHub Actions #1335 remains the only run on the new regression-test edit and failed before the quote fix. No fresh GitHub Unity compile result is available yet; run #1333 compile success is from the prior source revision. Do not mark the new C# tests as compiled or executed.


## 2027-01-01 — final worklog mirror pipelines
- After the worklog synchronization, all three latest GitLab pipelines passed: Battle #3271006867 (SHA 468b3ae6d4884732acaa9e915b9c339eca49d986), Progression #3271006927 (SHA 8244ec0c0c097515529a4ff9d7e28d2153c9d40b), UI #3271006983 (SHA abe659477114ae5e9e163784b385d2b0bc190c07).
- Their job traces confirm Python py_compile, ability validator, mirror validator and job success. These are static mirror checks only; no Unity C# compile or PlayMode execution.


## 2027-01-01 — art pipeline and ATB localization follow-up
- Branch HEAD before this follow-up: `a47eb7efc0dfaef9e13d18304f7783008a558c69`.
- CI #1352 (`fc6d102c816c560af9a925ed7fe9fef3ee54a248`) completed successfully: static validation and Unity C# compile-only passed; APK and PlayMode were skipped.
- CI #1353 failed in the disposable-copy patch stage, before compilation. Root cause: `ApplyAtbCombatSystem.py` still expected/generated the English `SPD` caption after the UI source had been localized. This is a patch-chain anchor mismatch, not a Unity compile error.
- Fix in progress: align both ATB UI replacement strings with Russian `СКР.`; keep a validator that prevents English `SPD` from returning.
- Added/updated the creature artwork crosswalk and checks for the menu/arena/Fx art pipeline. Visual review of all assets, bestiary archive extraction, and in-device layout are still outstanding.
- APK remains intentionally deferred. No APK job was run; PlayMode was skipped.


## 2027-01-01 — approved starter roster aligned with game plan
- Used the uploaded canonical game plan (dated 2027-01-01) as the source of truth for the first 18 creatures and their proposed four-element distribution.
- Corrected catalog assignments: Pella Air→Water, Nox Fire→Air, Fenra Earth→Air. Other 15 starter assignments already matched.
- Added validator assertions for all 18 named starter creatures and exact distribution Fire 5 / Water 4 / Earth 5 / Air 4. This prevents accidental drift from the game plan.
- No rarity, role, stats, skills, summon probabilities, or non-starter creature data changed. APK was not requested or built.
- Next ordered task: audit combat mechanics and status-effect interactions against the plan (ATB, cooldowns, auto-battle ×2, Hack/Rewrite/Glitch/Network/Erase), then review summon/collection/runes and story chapter I. Keep all findings and fixes in the worklog.


## 2027-01-01 — combat signature-effect audit
- Compared the approved game-plan effects (Hack, Rewrite, Glitch, Network, Erase) with the current ability contract and runtime adapter.
- Current adapter supports Damage, Heal, Shield, BuffAttack, ApplyBurn, Freeze, Stun and Cleanse. DebuffAttack, Summon and area-target rules currently fail closed. None of the five named GLIKA signature effects is implemented as a distinct runtime contract yet.
- Added Battle/SPECIAL_EFFECTS_DESIGN.md with explicit semantics, target rules, duration/stacking requirements, deterministic testing and a safe implementation order. This is a design handoff, not a claim that the mechanics are implemented.
- Avoided editing Abilities/AbilityContract.cs and Abilities/PassiveEventBus.cs because PR #2 overlaps those paths. No protected Unity source changed. No APK build.
- Next: reconcile PR #2 ability-contract changes with current branch; then implement Hack/Rewrite without disturbing existing status effects. Glitch, Network and Erase follow in the documented order.


## 2027-01-01 — PR #2 coordination audit before GLIKA signature effects
- Rechecked active HEAD: `15effed4b1a09b86cabe5738a36062d3a87b8120`; PR #2 remains open/draft and unmerged. PR head `fix/battle-abilities-passives` at `f0b0396279f21ccea66ba3934a6508a74756f043`, base `claude/review-fixes` at `ed424b3b042b74bf23eb592be6880966b0043be6`.
- PR #2 overlaps the exact shared ability/runtime integration paths needed for Hack and Rewrite: AbilityContract, AbilityRuntime, PassiveEventBus, ApplySummoningSystem, ability/passive integration generator, validators and GameCI workflow. It also introduces a temporary attack-debuff path, which is not the promised Hack or Rewrite behavior.
- The PR coordination request is posted; no Claude reply/review was present in the retrieved timeline at this audit. No overlapping source files were edited and no PR was merged.
- GitHub Actions #1356 (run ID `53129514809`) on HEAD `15effed4b1a09b86cabe5738a36062d3a87b8120`: static validation SUCCESS; Unity 6.3 C# compile-only SUCCESS on disposable project copy; Windows player, Android APK and PlayMode SKIPPED. No APK/player generated.
- Added `Battle/PR2_COORDINATION_AUDIT_2027-01-01.md` with exact overlap and safe next step. Next: reconcile ownership/changes with Claude, then implement Hack and Rewrite with focused tests. Protected Unity source, baseline and main remain untouched.


## 2027-01-01 — PR #2 deeper compatibility review
- Inspected the complete changed-file list and relevant patch hunks. PR #2 is broad: ability/passive runtime, a second battle integration generator, summon/save schema and instance-bound equipment, collection UI, art orchestration, workflow and validators.
- Found a direct API incompatibility: PR changes IPassiveExecutionContext from current CanTrigger + full PassiveEvent TryApply to IsRelevant + target/magnitude TryApply. Its new battle integration also differs from the current branch's event-context, deterministic-RNG, owner-policy and death-drain implementation. A blind merge would risk replacing existing behavior/tests.
- PR base is claude/review-fixes, not canonical work/ui-responsive-increment13. Chain migration/target limits and SaveVersion/equipment migration also need dedicated regression review.
- Decision: keep PR #2 open/unmerged; wait for Claude ownership/status response, then port only compatible hunks after tests. No PR code copied; no shared source edited. Next: coordinate PR ownership, then resume Hack/Rewrite on the agreed contract.


## 2027-01-01 — ATB and status lifecycle audit
- Rechecked the canonical working branch head `9ffbf005f1accf922c43c19cd2dfce8d8b3277c0`; it is 88 commits ahead of the already-merged Increment13 PR #3 base. PR #3 was merged before this work; no changes were made to `main`.
- Traced the disposable patch order for ATB, three active actions and auto-battle against the read-only Unity reference. Confirmed source-level turn flow: speed readiness, actor-only gauge reset, owner-turn cooldown decrement, affected-unit-turn Burn/Stun/Freeze processing, per-boss cadence, and auto-battle action fallback.
- Added `Battle/ATB_TURN_LIFECYCLE_AUDIT_2027-01-01.md` with the exact source-level trace and an eight-part PlayMode test matrix. This is an audit/handoff, not a claim that runtime behavior has passed.
- GitHub Actions #1358 (run ID `53131963390`) on this HEAD: static validation SUCCESS; Unity 6.3 C# compile-only SUCCESS on disposable project copy; Windows player, PlayMode and Android APK SKIPPED. No APK/player generated.
- Identified unclosed runtime-test decisions: exact cooldown boundary, simultaneous Stun+Freeze consumption, pause/resume and ×2 timing, and boss telegraph cadence. No combat source or balance values changed.
- Next: add isolated PlayMode tests when a supported runner is available; continue non-overlapping work while PR #2 ownership remains unconfirmed. Protected Unity source, baseline and `main` remain untouched.


## 2027-01-01 — summon, collection and rune audit
- Audited the 30-record summon catalog, all three scroll probability tables, the approved 18-name starter roster and the rune patch chain. No catalog, probability, balance, save or UI source was changed.
- Confirmed BASIC 55/28/12/4.5/0.5%, RARE 70/25/5%, LEGENDARY 100%; each table totals 10,000 basis points and every positive-weight rarity has a non-empty current pool. All 18 approved starters are present with Fire 5 / Water 4 / Earth 5 / Air 4.
- Traced the scroll consume/grant/refund transaction and the per-InstanceId six-slot rune loadout. The CI chain includes FixRuneEquipNoOp.py after ApplyRuneSystem.py; its guard is required because an equipped rune has zero inventory quantity.
- Rune review: 24 runes, four 6-piece sets, 2/4/6 thresholds +5/+10/+15%; upgrades +0..+15 with x1.0..x2.5 stat multiplier and 100..1500 gold cost. Upgrade level is keyed by RuneId, so copies of the same rune type share its level. Save v4→v5→v6 marks old completed stages as already claimed for rune drops.
- Found a confirmed Russian-localization gap: rune names, set IDs, stat abbreviations and the rune-drop log are emitted directly in English. Documented exact paths and safe correction in Battle/SUMMON_COLLECTION_RUNE_AUDIT_2027-01-01.md. The collection UI/workflow overlap PR #2, so no shared file was edited while Claude ownership is unconfirmed.
- This is a source/data audit only; no PlayMode, device save/reload, summon runtime or APK verification is claimed. Next: coordinate PR #2, then localize rune presentation with stable IDs and add save/equip/set/drop tests.


## 2027-01-01 — Chapter 1 story save-gate correction
- Source review found that the post-victory story hook was triggered on any battle victory, even when `CampaignProgress.RecordVictory` returned false. The presenter would then persist the scene as seen although campaign progress had not been saved.
- Updated `ApplyStorySystem.py` to initialize a local `storyEligible` flag, set it from the actual `saved` result, and show AfterVictory/ChapterComplete only when the victory save succeeded.
- Updated `validate_story_system.py` to require the save-success gate. The change is isolated to story installer/validator files; neither is in PR #2's changed-file list. No workflow or shared ability/collection files were changed.
- CI #1361 static validation passed, but its Unity compile job was cancelled by subsequent pushes before completion. Fresh CI #1367 (run ID `53133198889`) is running on the story-gate correction; wait for its result before claiming validation.
- No story text, scene IDs, campaign rewards or save schema changed. No PlayMode/device test or APK build. Protected Unity source, baseline and `main` remain untouched.


## 2027-01-01 — GitLab workstream sync completed
- Mirrored the successful Chapter 1 story save-gate correction and story validator to all three GitLab workstreams, preserving their independent branch histories.
- Added the ATB/turn-lifecycle audit and summon/collection/rune audit to the Battle workstream; added the summon/rune audit to Progression; added the rune-localization handoff to UI. Updated the story runtime handoff and all three worklogs.
- GitLab pipelines on the new commits all passed: Battle 3271193868 (SHA 513c2e0ec7b45efeba3612dd86df5098f3dada89), Progression 3271193941 (SHA f7af24dd7dea5e05e6078346f87805ca28cf6e6b), UI 3271195345 (SHA 48dc0d3282f1f87253d49d65eb33913a87d677e6).
- GitHub Actions #1370 remains the compile evidence for the story-save gate: static validation and Unity 6.3 C# compile-only both SUCCESS; no PlayMode, player or APK.
- PR #2 remains open Draft with no Claude ownership reply. No overlapping collection/ability/passive/workflow files were changed. No changes to main, baseline or protected Unity source.

## 2027-01-02 — first-clear scroll duplicate and rune localization
- Found a real reward bug: first clear granted summon scrolls twice. `ApplySummoningSystem.py` awarded BASIC, plus RARE on boss stages, then `ApplySummonAccess.py` awarded BASIC / RARE / LEGENDARY again.
- Kept the later single-scroll rule: normal stage BASIC, boss RARE, final stage LEGENDARY. Squad experience on first clear is unchanged. CI now rejects the old duplicate `GrantSummonScroll("BASIC", 1)` / `GrantSummonScroll("RARE", 1)` path.
- Localized rune presentation without renaming IDs: Russian rune names, set titles, ЗДР/АТК/ЗАЩ/СКР, and the battle drop log. Added leftover startup/ability-reject phrases to the localization table.
- Static patch chain and validators passed locally. Unity 6.3.0f1 batch compile of the disposable copy succeeded with return code 0 and no `error CS` lines. PlayMode and device checks are still outstanding.
- Local Android APK built successfully after a Gradle MAX_PATH retry: `Builds/Android/GLIKA-SUMMONERS.apk` (39,992,300 bytes), package `com.glika.summoners`, ARM64, minSdk 26. First Gradle attempt failed because the sandbox cache path exceeded 260 characters; rebuild used `GRADLE_USER_HOME=C:\g`.
- Protected Unity source, baseline and `main` remain untouched.

## 2027-01-02 — combat FX quality
- Replaced the 256px combat effect textures with 512px art (`bolt` 2048x512): slash, burst, flame, lightning, spark, glow, ring, shard, shield and leaf.
- Unity now imports these FX textures uncompressed, without mipmaps, and with alpha-as-transparency so Android does not smear the edges.
- Creature portraits were not replaced.

## 2027-01-02 — GLIKA MATRIX visual pass, first slice
- Owner asked to rework the game to the latest GLIKA MATRIX plan and said old fantasy pictures do not fit.
- Original art was archived, not deleted: `Art/OriginalFantasy/`, `MenuArt/OriginalFantasy/`.
- Replaced five battle arenas with dark neon-green Matrix scenes.
- Replaced first creature set: IGNIS, SHIP, BRUM, FROST, VOLT, CINDER, CINDER_ALPHA, Ketta, MOSS, BASALT, GLACIER.
- Remaining catalog creatures, shop icons, five story chapters, three unique skills, passives and GLIKA signature effects are still unfinished.

## 2027-01-02 — GLIKA MATRIX visual pass, remaining creatures and menu
- Replaced the remaining fantasy creature pictures with original GLIKA MATRIX sprites: 32 files in `Art/*.png`, 1024 RGBA with keyed transparency. This covers the rest of the 30-creature catalog plus SPARK, MOSSHEART_COLOSSUS and MATRIX_SOVEREIGN.
- Replaced menu `backdrop.jpg` and shop icons IGNIS_SIGIL, VOLT_TALISMAN, TITAN_PLATE, EMERALD_CLOAK. MATRIX_CORE was already Matrix.
- Original pictures remain in local `Art/OriginalFantasy/` and `MenuArt/OriginalFantasy/`; those archive folders stay untracked.
- No catalog stats, passives, skills, elements or story text changed. Signature effects Hack/Rewrite/Glitch/Network/Erase are still unimplemented. Chapters 2–5 are still unfinished. No fifth element was added.
- Patch chain applied to the disposable Unity copy: 43 creature pictures installed. Static validators passed: catalog, ability, story, combat mechanics, fighter-skill handoff, and `validate_unity_project.py` (171 checks). Local Unity 6.3.0f1 batch compile of the disposable copy exited 0 with no `error CS` lines.
- PlayMode and device checks are still outstanding. APK was not rebuilt. Nothing committed or pushed. Protected Unity source, baseline and `main` remain untouched.

## 2027-01-02 — local Android APK after remaining Matrix art
- Rebuilt the local Android ARM64 APK from the disposable Unity copy after confirming `Assets/_Project/Resources/Creatures` matched the 43 current Matrix PNGs and `Assets/_Project/Resources/Menu` matched the 11 current menu JPGs, including `backdrop.jpg` and shop icons IGNIS_SIGIL, VOLT_TALISMAN, TITAN_PLATE, EMERALD_CLOAK.
- Unity 6.3.0f1 batchmode `GlikaAndroidBuild.BuildAndroidApk` succeeded with `GRADLE_USER_HOME=C:\g`. Output: `Builds/Android/GLIKA-SUMMONERS.apk` (49,457,608 bytes), package `com.glika.summoners`, ARM64 (`arm64-v8a`), minSdk 26.
- The player pack includes the new Matrix creature and menu pictures: Unity imported those Resources during this build, the size report lists them, and the APK contains all 43 creature resource GUIDs plus the new backdrop and shop icons. Previous APK was 39,992,300 bytes from 00:57.
- `Build-Android.ps1` returned immediately because Unity.exe is a GUI process; the Editor continued and finished with return code 0. No MAX_PATH retry was needed on this run.
- PlayMode and device install are still outstanding. This APK step did not commit or push. Protected Unity source, baseline and `main` remain untouched.

## 2027-01-02 — remove leftover fantasy art and story presentation
- Owner reviewed the APK and asked to remove the old story and old graphics completely. Mechanics stay if they are generic and still in the plan.
- Deleted local archives `GLIKA-SUMMONERS-PATCHES/Art/OriginalFantasy/` and `MenuArt/OriginalFantasy/`. `ApplyCreatureArt.py` and `ApplyMenuArt.py` now refuse those folders. Playable Resources still use the 43 Matrix creature PNGs and 11 Matrix menu JPGs.
- Added `ApplyMatrixPresentation.py`. It rewrites campaign stage titles, chapter labels and fantasy achievement text. Chapter I uses the existing Matrix stage names: Первый сигнал, Зелёный коридор, Осколки памяти, Ложный рассвет, Нулевой страж. Chapters II–III use only plan titles «Свободные» and «Хранители Ядра». Stage 15 stays «Владыка Матрицы». Enemy IDs, rewards, arena IDs and save schema are unchanged.
- Chapter 1 Matrix dialogues stay. The intro scene title is now «ПЕРВЫЙ ВЗМАХ» from the latest plan. Chapters 2–5 still have no dialogues, unique bosses or stage scripts in the plan, so none were invented.
- Kept ATB, summon, collection, runes, auto-battle, four elements and current skill numbers. Reworked only leftover fantasy display text for campaign, achievements and a few root/forest skill phrases.
- Not remade, because the plan still lacks data: Hack/Rewrite/Glitch/Network/Erase, catalog passives, unique three-skill kits, evolution costs, Energy element, chapters IV–V stages.
- Disposable Unity copy was rebuilt from the protected source and the full patch chain. Catalog, ability, story, combat and fighter-handoff validators passed. CI-style `validate_unity_project.py` passed 171 checks. Local Unity 6.3.0f1 compile exited 0 with no `error CS` lines.
- Local Android APK rebuilt with `GRADLE_USER_HOME=C:\g`: `Builds/Android/GLIKA-SUMMONERS.apk` (49,458,476 bytes), package `com.glika.summoners`, ARM64. APK metadata contains the new Matrix stage titles and does not contain `Overgrown Path` / `Deepwood Echo` / `OriginalFantasy`. PlayMode and phone install are still outstanding. Nothing committed or pushed. Protected Unity source, baseline and `main` remain untouched.

## 2027-01-02 — leftover fantasy collection and skill presentation
- Continued the Matrix cleanup after the campaign title pass. Player-facing collection/codex text now uses the plan word «Эхо» instead of leftover «герои/хранители».
- Fantasy faction names are no longer shown on the summon card. Skill IDs and numbers stay; display names without plan data now use the existing effect labels such as «Удар», «Лечение» and «Щит». No unique skill kits, passives, Hack/Rewrite numbers or chapter 2–5 scripts were invented.
- Disposable Unity copy was rebuilt from the protected source and the full patch chain. Catalog, ability, story, combat and fighter-handoff validators passed. CI-style `validate_unity_project.py` passed 171 checks. Local Unity 6.3.0f1 compile exited 0 with no `error CS` lines.
- Local Android APK rebuilt with `GRADLE_USER_HOME=C:\g`: `Builds/Android/GLIKA-SUMMONERS.apk` (49,457,672 bytes), package `com.glika.summoners`, ARM64. APK metadata contains «ПРИЗЫВ И ЭХО» and «КОДЕКС ЭХА», and does not contain «Песнь корней», «Дети леса» or «ПРИЗЫВ И ГЕРОИ». PlayMode and phone install are still outstanding. Nothing committed or pushed.

## 2027-01-02 — owner remarks: SW-like layout, mission art, shop/summon, hits
- Owner reviewed the APK: icon layout was not like Summoners War, graphics barely changed, hits were weak, mission text was hard to read, shop and summon still looked old. Follow-up: mission text must sit on themed background art.
- Battle HUD now has a bottom squad portrait strip, large skill buttons, separate target/auto/speed/pause icons and a readable turn queue. Shop and summon are fullscreen Matrix panels. Functions stayed: buy/equip, scrolls, collection, squad, runes.
- Mission card uses large chapter/title/reward text over existing Matrix art: stage 1 `backdrop`, 2 `arena_deepwood`, 3 `arena_frozen`, 4 `arena_fire`, 5 `arena_void`, chapter II `arena_emerald`, chapter III `arena_void`. No new story text or OriginalFantasy art.
- Hit FX are stronger white/grey flashes, trails, shake and larger damage numbers. No new combat mechanics and no Hack/Rewrite numbers.
- Disposable Unity copy was rebuilt from the protected source and the full patch chain. Catalog, ability, story, combat and fighter-handoff validators passed. CI-style `validate_unity_project.py` from `НЕ ТРОГАТЬ` passed 171 checks. Local Unity 6.3.0f1 compile exited 0 with no `error CS` lines.
- Local Android APK rebuilt with `GRADLE_USER_HOME=C:\g`: `Builds/Android/GLIKA-SUMMONERS.apk` (49,459,540 bytes). APK metadata contains `MissionArt`, Matrix arena paths, «ШКАЛА ХОДОВ», «ОТРЯД» and «ПРИЗЫВ И ЭХО», and does not contain OriginalFantasy / Overgrown Path / «ПРИЗЫВ И ГЕРОИ». PlayMode and phone install are still outstanding. Nothing committed or pushed. Protected Unity source, baseline and `main` remain untouched.

## 2027-01-02 — TZ rework, green plaques, APK update, mismatch pass
- Re-read `GLIKA SUMMONERS — план игры.docx`. Implemented only TZ names/meanings that exist. Did not invent unique skill kits, passives, evolution costs, Rewrite/Network/Erase numbers, Glitch outcomes, or chapter II–V dialogues/stages.
- Removed leftover green rectangular plaques: menu progress, battle bar/order/log/turn/squad backings, mission green border, collection hero-detail and rune slots, story card outline, collection selected-card green fill. Functions and Russian text stayed. Uncommon rarity color remains a text accent, not a plaque.
- World map shows chapters I–V with TZ titles and one-line meanings. Chapters IV–V stay locked because the plan has no stages.
- Collection now shows TZ roles атака/защита/поддержка/контроль and the three existing combat actions: удар, умение, мощный удар.
- Hack now fires in combat from existing control skills and enemy control, lasts 1 turn, closes skills, leaves basic action. Auto-battle attacks while Hacked. Rewrite/Glitch/Network/Erase stay unused hooks because the plan has no numbers or outcome list.
- Android update: previous APKs stayed `versionCode` 1. New APK is `com.glika.summoners` `versionCode` 3 / `1.0.3`, same Android Debug SHA-256 `81363dffbb514e50dbbd2a573f9f3857575ac488591ad9f27f5abf10de73c6ef`. One last uninstall should not be needed if the phone already has that debug cert.
- Validators: catalog, ability, story, combat, fighter-handoff PASS. Disposable `validate_unity_project.py` 192 checks PASS. Unity 6.3.0f1 compile exited 0 with no `error CS`.
- Local APK: `Builds/Android/GLIKA-SUMMONERS.apk` (49,447,812 bytes), ARM64. PlayMode and phone install still outstanding. Nothing committed or pushed.

## 2027-01-02 — TZ leftover Matrix names, world title, APK 4
- Re-read `GLIKA SUMMONERS — план игры.docx`. Implemented only TZ names that exist. Did not invent unique skill kits, passives, evolution costs, Rewrite/Network/Erase numbers, Glitch outcomes, chapter II–V dialogues/stages, or 20–30 stage lists.
- World map header is now «КОД РЕАЛЬНОСТИ» from the plan. Stage 15 title «Владыка Матрицы» replaced with chapter III title «Хранители Ядра», because the plan has no unique boss name. Leftover «Матрица» display text was replaced with plan words: Ядро, Хранители Ядра, Код Реальности. Shop cloak name no longer uses leftover fantasy «Изумрудный плащ».
- Owner tray/service/close-X request was cancelled as sent to the wrong chat. No tray, service, or Windows close-to-tray code was added.
- End check against the plan: remaining gaps are only those blocked by missing plan data. Validators: catalog, ability, story, combat, fighter-handoff PASS. Disposable `validate_unity_project.py` 192 checks PASS. Unity 6.3.0f1 compile exited 0 with no `error CS`.
- Local APK: `Builds/Android/GLIKA-SUMMONERS.apk` (49,462,168 bytes), `com.glika.summoners`, `versionCode` 4 / `1.0.4`, ARM64. APK metadata contains «КОД РЕАЛЬНОСТИ», «Хранители Ядра», «ПЕРВЫЙ ВЗМАХ», «ПРИЗЫВ И ЭХО», and does not contain «Владыка Матрицы» / OriginalFantasy / Overgrown Path. PlayMode and phone install still outstanding. Nothing committed or pushed.

## 2027-01-02 — TZ first-release roster of 18
- Rechecked the plan after the previous TZ pass. The plan names exactly 18 first-release creatures. Collection and summon still offered 30 catalog records, including Alden, Brann, Elowen and other names absent from the plan.
- Added `ApplyTzFirstRelease.py`. Summon and the collection list now use only Asha, Seli, Serah, Zerik, Ketta, Lysette, Orrin, Pella, Rusk, Dorn, Mira, Mosskin, Thornak, Toma, Tarin, Vey, Nox, Fenra. The 30-record catalog file stays for old saves. Already owned extra creatures still appear in the collection. Epic/Legendary plan creatures are unnamed, so those rarity rolls fall back to Rare among the 18. No unique skills, passives, evolution costs, Rewrite/Network/Erase numbers, Glitch outcomes, or chapter II–V dialogues/stages were invented.
- Validators: catalog, ability, story, combat, fighter-handoff PASS. Disposable `validate_unity_project.py` 192 checks PASS. Unity 6.3.0f1 compile exited 0 with no `error CS`.
- Local APK: `Builds/Android/GLIKA-SUMMONERS.apk` (49,464,724 bytes), `com.glika.summoners`, `versionCode` 5 / `1.0.5`, same Android Debug SHA-256 `81363dffbb514e50dbbd2a573f9f3857575ac488591ad9f27f5abf10de73c6ef`. PlayMode and phone install still outstanding. This pass did not commit or push.

## 2027-01-02 — chapters II-V grid campaign from owner spec
- Rewrote `TzGridCampaign.v1.json` and `Redesign/GlikaGridCampaign.cs` from the owner chapter II-V spec. Invented draft numbers were removed: generic cells, clone damage, laser HP, copied damage, Impulse +2.
- Catalog is 28 stages. Chapter I stays Echo. Stages 6-28 use credits and cores only. Unlock: II after 5, III after 11, IV after 17, V after 22. Replay does not grant rewards twice. Save version 7 stores credits, cores, skill levels and Erase unlock.
- Dialogues for stages 6, 12, 18, 23, 28 go through `GlikaStoryPresenter` and show once. Chapter I story JSON was not rewritten.
- Skill level is stored and bought at 1 core + 50 credits, then 2 cores + 120 credits. Level does not change power. Core totals II=5 III=4 IV=4 V=5 match stage rewards. Ending C is not given a hidden core source.
- Validators: `validate_tz_grid_campaign.py`, story, catalog, ability, combat, fighter-handoff PASS. Protected `validate_unity_project.py` PASS. Unity 6.3.0f1 compile return code 0, no `error CS`. PlayMode was not run. APK was not built. Nothing committed or pushed.

## 2027-01-02 — audit return for chapters II-V
- Independent audit rejected the first II-V implementation. Stage titles, speakers, ending texts and buttons are now the Russian spec names. Campaign HUD for chapters II-V shows credits.
- The first audit return still left invented runtime values: patrol cells and facing, Glitch cells 3 and 4, next wave every turn, Impulse dash of 1 cell, `missNext`, auto boss phase timers, and stage 6 splash only on explode. Those were not spec numbers.
- Validators after the audit return: `validate_tz_grid_campaign.py`, story, catalog, ability, combat, fighter-handoff PASS. Unity compile and PlayMode were not run in this pass. Step 12 is NOT DONE: stages 6-28 were not played. Nothing committed or pushed. APK was not built.

## 2027-01-02 — second audit return for chapters II-V
- Stage 6 now shares 50% damage to the other linked drone during combat for 2 turns, then self-destructs. Linked drones still attack.
- Skill buttons are Сеть, Маскировка, Глитч, Перезапись, Импульс, Стирание, Перехват. Stage 20 title stays Свалка; the mini-boss is Плавун. Chapters II-V campaign map shows cores.
- Invented placements, wave timers, Impulse distance, Glitch duration outside stage 8, and non-Architect phase switch timers were removed. Missing owner numbers stay open gaps. Stage 16 is blocked pending path length.
- Step 12 is NOT DONE. Nothing committed or pushed. APK was not built.

## 2027-01-02 — owner canon and TZ2 for chapters II-V
- Owner missing-data canon and TZ2 placements were written into `TzGridCampaign.v1.json`, `GlikaGridCampaign.cs`, save hidden-core grants, and `validate_tz_grid_campaign.py`.
- II-1 self-destruct is 2 turns. II-3 is 8x3 with bridge (2,2)..(7,2). CSV turn limits are soft except hard fail on stages 16 and 25. Architect phases are 60-41 / 40-21 / <=20. Ending C needs 21 cores and all skills level 3.
- Validators: tz grid, story, catalog, ability, combat, fighter-handoff PASS. Unity compile and PlayMode were not run. Step 12 is NOT DONE. Nothing committed or pushed. APK was not built.

## 2027-01-02 — audit return: runtime must execute owner TZ
- Runtime now executes one action per turn, disables skills without energy, copies clone skills, uses Impulse ignoreCells, restores Rewrite shields, and applies Erase by level.
- Owner gaps left open: II-3 player start, II-6/V-5 summon HP, V-3 fail turret coords, patrol routes outside II-2.
- Validators PASS. PlayMode was not run. Step 12 is NOT DONE. Nothing committed or pushed. APK was not built.

## 2027-01-02 — second post-rework audit for chapters II-V
- Erase L1 now targets enemy shield/regen before the player buff. V-3 regen stops only after Erase. II-4 Rewrite stays off through turn 3. II-4 fail after 4 turns restores shield 6 and +2 damage.
- Clones move 1 cell. IV-5 drones are summons. III-4 remains completable after timer fail. V-3 fail turrets without coords do not attack. II-3 Impulse is required for the 5-turn limit.
- Damage type numbers remain an owner gap. Validators PASS. PlayMode was not run. Step 12 is NOT DONE. Nothing committed or pushed. APK was not built.

## 2027-01-02 — latest audit return for chapters II-V
- V-3 puzzle fail now spawns 3 turrets without invented coordinates and closes the stage as failed.
- V-3 Net binds only the two drones and does not bind the turret.
- V-3 HP script 46/40/36/26/26 applies only after Glitch on the turret. Without that Glitch, combat uses CSV damage: drones on turns 1 and 3, boss and turret on turns 2 and 4.
- Removed the leftover false ownerGap that III-5 pathLength 8 conflicts with start/exit. Manhattan (1,2) to (8,3) is 8.
- Validator now fails if V-3 can hang after fail, if Net can bind the V-3 turret, or if the HP script applies without Glitch.
- Owner gaps left open: skill ranges, II-3 start, II-6/V-5 summon HP, V-3 fail turret coords, patrol routes, damage type numbers, penalty spawn layouts.
- Validators PASS. PlayMode was not run. Step 12 is NOT DONE. Nothing committed or pushed. APK was not built.

## 2027-01-02 — V-3 Net must bind both drones
- V-3 Net now sets puzzleStep to 3 only when at least two living drones are bound. Fewer than two bound drones does not complete the puzzle step.
- Validator fails if V-3 Net can advance with fewer than 2 bound drones.
- Validators PASS. PlayMode was not run. Step 12 is NOT DONE. Nothing committed or pushed. APK was not rebuilt in this pass. An APK rebuild did occur earlier at 17:14: Builds/Android/GLIKA-SUMMONERS.apk, versionCode 9 / 1.0.9.

## 2027-01-02 — Net damage share follows TZ1 on all stages
- When a linked target takes damage, the Net share now goes to the other linked targets on every stage that uses Net, including V-3.
- IV-4 three-shield Net uses the current Net level percent: L1 50, L2 65, L3 75. It no longer always uses 50 or hits unlinked units.
- Validator fails if share applies only on II-1, or if IV-4 ignores Net level.
- Validators PASS. PlayMode was not run. Step 12 is NOT DONE. Nothing committed or pushed. APK was not rebuilt.

## 2027-01-02 — Rewrite +50% only where the owner named it
- Rewrite still removes shield for the skill/stage duration.
- The +50% incoming damage bonus applies only when the stage JSON has rewriteDamageTakenPct, currently II-4 and V-3.
- Validator fails if Rewrite invents a global +50% fallback.
- Validators PASS. PlayMode was not run. Step 12 is NOT DONE. Nothing committed or pushed. APK was not rebuilt.

## 2027-01-02 — Net timer, IV-4 share gate, shield path
- Self-destruct after the Net timer now happens only on II-1. Other stages only end the link.
- IV-4 shares damage only after all three shields are linked.
- Shared Net damage now uses the same shield/HP path as a normal hit.
- Validator fails if TickBind kills linked units outside II-1, if IV-4 shares before 3 links, or if share bypasses shield.
- Validators PASS. PlayMode was not run. Step 12 is NOT DONE. Nothing committed or pushed. APK was not rebuilt.

## 2027-01-02 — Net timer after enemy actions
- TickBind now runs after EnemyAct. II-1 self-destruct happens at the end of the second linked turn, after the drones have acted.
- When Net ends, clonesLinked is cleared so III-6 clone hits no longer share damage to the boss.
- Validator fails if TickBind runs before EnemyAct, or if clonesLinked stays true after Net ends.
- Validators PASS. PlayMode was not run. Step 12 is NOT DONE. Nothing committed or pushed. APK was not rebuilt.

## 2027-01-02 — V-2 clone attack and III-6 bound clone share
- V-2 clones still copy Stealth, but TZ2 AI is move 1 and attack at range 1. They no longer stealth every turn and skip the attack.
- III-6 clone hits share damage to the boss only while Net is active and that clone is still bound.
- If linked clones die before the Net timer ends, clonesLinked is cleared immediately. A later summoned clone does not inherit the old link.
- Validator covers both rules.
- Validators PASS. PlayMode was not run. Step 12 is NOT DONE. Nothing committed or pushed. APK was not rebuilt.

## 2027-01-02 — owner canon closes remaining II-V gaps
- Skill targeting now uses Manhattan radius: Rewrite 3, Glitch 2, Net 4, Erase 2, Stealth 0. Impulse stays movement 2/3/4. Basic attack stays range 1. Skills no longer hit FirstAlive from any cell.
- II-3 player start is (1,2), exit is (8,2). startGap removed. Impulse remains required for the 5-turn limit. After the limit, one turret HP 10 dmg 4 appears at (8,3).
- II-6 summons 2 drones every 2 turns, HP 6 dmg 2, max 2, at (9,2) and (9,6), at the start of the boss turn. V-5 uses HP 8 dmg 3 with the same timing and coords. summonHpGap removed.
- V-3 fail marks the stage failed, spawns turrets at (8,1), (8,5), (5,6) at the start of turn 6, then closes as failed. failTurretCoordsGap removed.
- Patrol routes: III-5 (4,2)<->(6,2) and (4,5)<->(6,5); V-4 wave 2 (8,2)<->(6,2) and (8,4)<->(6,4). II-2 unchanged. Patrols without a route still do not walk to (0,0).
- Damage types Ф/Э implemented: III-6 Инверсия every 3 turns for 2 turns, attack 4 to 3; IV-3 polarity every 2 turns, resist 0.5 / vulnerable 1.5; IV-5 same plus 3 damage orthogonal radius 1. Player start type was not named; physical Ф is the baseline because basic attack 4 becomes 3 on inversion.
- Closed items removed from ownerGaps. Remaining ownerGaps: none from this canon.
- ApplyTzGridCampaign.py installed the data into the disposable Unity copy. Validators: tz grid, story, catalog, ability, combat, fighter-handoff PASS.
- PlayMode was not run. Step 12 is NOT DONE. Nothing committed or pushed. APK was not rebuilt.

## 2027-01-02 — occupancy and stage 9 PlayMode bugs
- Player Step now refuses a cell occupied by a living unit. Impulse reverts if the landing cell is occupied.
- Enemy MoveToward and patrol FollowRoute use CanOccupy, which refuses the player cell and any other living unit.
- Adjacent units can attack again because they no longer stack on the same cell.
- PlayMode: stage 9 closed after Rewrite. Stages 11 and 27: boss stayed on a neighbouring cell, boss HP dropped, no shared cell. Stage 11 was not cleared, Erase did not unlock. Stage 27 was not cleared; Architect phases 40-21 and <=20 were not confirmed.
- Validators PASS. Full 6-28 clear is not claimed. Step 12 is NOT DONE. Nothing committed or pushed. APK was not rebuilt.

## 2027-01-02 — PlayMode 10-28, V-3 Rewrite cooldown, safe visual polish
- PlayMode stages 10-28: cleared 10, 12, 13, 15, 16, 18, 19, 20, 23, 26. Stage 28 epilogue closed only after test unlock, not after Architect.
- Stages 11, 14, 17, 21, 22, 24, 25, 27 were played and not cleared. Smotritel min HP 32, Erase did not unlock from a real stage 11 win. Architect min HP 52; phases 40-21 and <=20 were not reached.
- Occupancy held: no shared cells.
- TZ runtime fix: V-3 Rewrite no longer applies combat cooldown, matching puzzle Rewrite. Combat numbers unchanged.
- Safe visual polish: HP bars over units, slightly higher readable camera, larger grid skill buttons, primitive floor/rune lines hidden so they do not fight the owner arena plate. Owner PNGs unchanged. No new character art. No 3D.
- Validators PASS. Full 6-28 clear is not claimed. Step 12 is NOT DONE. Nothing committed or pushed. APK was not rebuilt.

## 2027-01-02 — remaining stages PlayMode, stealth duration, Net share
- PlayMode remaining stages 11, 14, 17, 21, 22, 24, 25, 27. Owner combat numbers unchanged. No commit, push, or APK. Owner art unchanged.
- Runtime fix: Stealth duration is not consumed on the cast turn, so backstab can happen on the following turn. Net share uses incoming hit damage and still goes through shield/HP.
- Stage 14 cleared. Stages 11, 17, 21, 22, 24, 25, 27 not cleared.
- Stage 11: Erase locked; Rewrite window dropped Smotritel 40 to 32; player died. TZ conflict: weakness is Erase shield, Erase unlocks only after this win.
- Stage 27: Erase removed shield 12; Architect min HP 44; phases 40-21 and <=20 not reached. Erase was a test flag, not a real stage 11 unlock.
- Stage 25: Rewrite applied; Glitch/Net/Erase cannot finish inside 5 turns with one action per turn and owner radii.
- Validators PASS. Full 6-28 clear is not claimed. Step 12 is NOT DONE.
