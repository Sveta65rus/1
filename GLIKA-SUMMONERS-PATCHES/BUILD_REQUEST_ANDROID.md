# GLIKA: SUMMONERS — Android build request

This commit intentionally triggers the guarded Android ARM64 APK job after the static validation job succeeds.

- Unity: 6000.3.0f1
- Target: Android ARM64
- Output: Builds/Android/GLIKA-SUMMONERS.apk
- Source Unity project remains in `НЕ ТРОГАТЬ/GLIKA-SUMMONERS-UNITY`; the workflow builds a disposable copy.
- `main` is not modified.

## Build attempt

- Trigger: fresh `[build-apk]` commit after static validation passed on the preceding branch head.
- Concurrency: `cancel-in-progress: false`; do not push further commits while this build is running.
- The build result must be verified from the workflow run and APK artifact, not inferred from the trigger.
