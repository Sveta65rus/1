# Static validation

The project contains a static validator at `ci/validate_unity_project.py`. It checks the Unity package manifest, editor version metadata, scene and script GUID references, build-scene registration, campaign data, save/progression features, Android build configuration, Android safe-area layout, and C# syntax.

Run it from the `НЕ ТРОГАТЬ` directory in PowerShell:

```powershell
py -m pip install tree-sitter tree-sitter-c-sharp
py .\GLIKA-SUMMONERS-UNITY\ci\validate_unity_project.py
```

A passing static validation is not a Unity Editor compilation, Play Mode test, Android build, or physical-device test. A release APK is not considered ready until the checks in [BUILD_ANDROID.md](BUILD_ANDROID.md) are completed.


## Starter asset preflight

The Android build method calls `GlikaSummonersAssetFactory.EnsureStarterRosterAssets()` before `BuildPipeline.BuildPlayer`. It creates or repairs the five starter creature and skill assets under `Assets/Resources/GLIKA`, saves and refreshes the AssetDatabase, then validates stable IDs, positive base stats and expected skill values (including IGNIS burn, SHIP heal, BRUM shield and VOLT chain settings). A missing or mismatched starter asset stops the build before APK compilation.

## GameCI automation

The workflow `.github/workflows/glika-summoners-gameci.yml` runs the static validator, then builds Android APK and Windows x64 artifacts with GameCI. It runs on pushes to non-main branches, pull requests targeting `main`, and manual dispatch.

Required Unity license secrets must be configured in GitHub repository settings before Unity build jobs can activate. Missing or invalid license secrets cause the GameCI build jobs to fail; the static validation job remains independent.

Artifacts are named `GLIKA-SUMMONERS-Android-APK` and `GLIKA-SUMMONERS-Windows-x64` and are retained for 14 days. The Android build uses the project's dedicated ARM64/IL2CPP build method and writes to `НЕ ТРОГАТЬ/Builds/Android/GLIKA-SUMMONERS.apk`.

CI success is not a release approval: physical Android installation, launch, campaign battle, save/relaunch, and visual QA remain mandatory.
