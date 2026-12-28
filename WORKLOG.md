# GLIKA: SUMMONERS — WORKLOG

## Branch
GitHub: `claude/review-fixes`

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
