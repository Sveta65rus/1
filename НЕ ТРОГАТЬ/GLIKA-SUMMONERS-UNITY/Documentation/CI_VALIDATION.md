# Static validation

The project contains a static validator at `ci/validate_unity_project.py`. It checks the Unity package manifest, editor version metadata, scene and script GUID references, build-scene registration, campaign data, save/progression features, Android build configuration, Android safe-area layout, and C# syntax.

Run it from the `НЕ ТРОГАТЬ` directory in PowerShell:

```powershell
py -m pip install tree-sitter tree-sitter-c-sharp
py .\GLIKA-SUMMONERS-UNITY\ci\validate_unity_project.py
```

A passing static validation is not a Unity Editor compilation, Play Mode test, Android build, or physical-device test. A release APK is not considered ready until the checks in [BUILD_ANDROID.md](BUILD_ANDROID.md) are completed.
