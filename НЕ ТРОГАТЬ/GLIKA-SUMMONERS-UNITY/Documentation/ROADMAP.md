# GLIKA: SUMMONERS — roadmap

## Milestone 0 — project foundation
- [x] Unity 6.3 project structure, battle scene and Android-first landscape target.
- [x] GitHub migration on an isolated feature branch; `main` remains untouched.
- [x] Repository validation for metadata, scene/script GUID references and C# syntax.
- [ ] Open and validate with Unity 6.3 Editor.
- [ ] Confirm package resolution, generated URP assets and active render pipeline in Editor.
- [ ] Add Unity Editor compilation and Play Mode tests.

## Milestone 1 — combat prototype
- [x] Five-versus-five roster, speed-based turn queue and target selection.
- [x] Attack, signature skills, Defend, cooldowns and enemy turn logic.
- [x] Burn, freeze, stun, shields, healing and elemental strengths/resistances.
- [x] Enemy AI prioritises weakened and elementally vulnerable guardians.
- [x] Combat feedback: hit reactions, strike movement, impact effects and floating damage/recovery numbers.
- [ ] Verify the complete battle loop in Unity Play Mode.
- [ ] Balance values through repeatable playtesting.

## Milestone 2 — campaign and progression
- [x] 15 stages across three regions, with three named boss encounters.
- [x] Sequential stage unlocks, retry/next-stage flow and fixed first-clear rewards.
- [x] Summoner XP/levels and individual XP/levels for all five guardians.
- [x] Five equipment items, persistent inventory, purchase/equip flow and stat bonuses.
- [x] Seven achievements and guardian codex.
- [x] Versioned local JSON save, temporary write, backup and recovery.
- [ ] Add deterministic Unity EditMode tests for progression, equipment and save migration.
- [ ] Verify save behavior on Android storage.

## Milestone 3 — visuals and UX
- [x] Five distinct procedural guardian silhouettes and boss visual treatment.
- [x] Three region-specific procedural arena themes.
- [x] Idle motion, strike lunge, hit reaction, elemental impact and floating combat feedback.
- [x] Stage preview, guardian codex, equipment shop and battle HUD.
- [x] Pause/resume overlay and return-to-campaign flow.
- [x] Runtime HUD safe-area fitting for Android display cutouts.
- [ ] Replace primitive models with original production meshes, rigging and animation clips.
- [ ] Add authored environment assets, polished VFX, audio and accessibility controls.
- [ ] Review HUD layout on multiple Android aspect ratios and safe areas.

## Milestone 4 — PvE content
- [x] Fifteen campaign encounters with varied enemy line-ups.
- [x] Cinder Alpha, Mossheart Colossus and Matrix Sovereign signature abilities.
- [x] One-round boss attack telegraphs with visual warning.
- [x] Stage-based enemy stat scaling.
- [ ] Add boss telegraphs and multi-phase behavior.
- [ ] Add dungeons and optional challenge encounters.
- [ ] Balance all 15 stages in actual playtests.

## Milestone 5 — release preparation
- [ ] Unity Editor import, compile and scene-load verification.
- [ ] Android APK/AAB build and physical-device QA.
- [ ] Performance and memory profiling on target devices.
- [ ] Save migration, localization, accessibility and audio review.
- [ ] Store assets, privacy information and release checklist.

## Verification boundary

The repository includes a static validator for project metadata, references, progression features and C# syntax. It is not a Unity Editor build pipeline. The GitHub working branch has not yet been compiled in Unity. No APK has been produced or tested. The current visual content is a procedural prototype and requires replacement/polish before release.
