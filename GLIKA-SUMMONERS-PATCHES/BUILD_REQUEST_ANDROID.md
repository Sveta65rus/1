# GLIKA: SUMMONERS — Android build request

This commit intentionally triggers the guarded Android ARM64 APK job after the static validation job succeeds.

- Unity: 6000.3.0f1
- Target: Android ARM64
- Output: Builds/Android/GLIKA-SUMMONERS.apk
- Source Unity project remains in `НЕ ТРОГАТЬ/GLIKA-SUMMONERS-UNITY`; the workflow builds a disposable copy.
- `main` is not modified.
