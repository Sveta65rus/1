# GitLab validation

The `feature/glika-summoners-unity` branch has its own CI workflow. It does not run the repository's Android APK pipeline. The workflow checks the package manifest, Unity version metadata, scene and script GUID references, build-scene registration, and C# syntax using a C# parser.

This is repository/static validation, not a Unity Editor compilation or Play Mode test. A real Unity batch-mode build still requires a compatible Unity Editor image and a valid Unity license supplied securely to GitLab CI variables. No license or signing secret is stored in this repository.
