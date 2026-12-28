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
