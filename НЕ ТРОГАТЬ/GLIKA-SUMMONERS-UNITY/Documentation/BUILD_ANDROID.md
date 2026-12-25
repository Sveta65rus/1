# Android APK build

## Target

- Unity Editor: 6000.3.x (the project is pinned in ProjectSettings/ProjectVersion.txt).
- Platform: Android.
- Scripting backend: IL2CPP.
- Architecture: ARM64.
- Package ID: `com.glika.summoners`.
- Orientation: landscape.
- Output: `НЕ ТРОГАТЬ/Builds/Android/GLIKA-SUMMONERS.apk`.

## Required Unity modules

Install Android Build Support for the matching Unity Editor version, including Android SDK & NDK Tools and OpenJDK.

## Build on Windows

From PowerShell, run:

```powershell
cd "<path-to-repository>\НЕ ТРОГАТЬ\GLIKA-SUMMONERS-UNITY"
.\Build-Android.ps1
```

If Unity Hub installed the Editor in a non-standard location:

```powershell
.\Build-Android.ps1 -UnityPath "C:\Program Files\Unity\Hub\Editor\6000.3.0f1\Editor\Unity.exe"
```

The script writes the Editor log beside the APK in `НЕ ТРОГАТЬ/Builds/Android/build.log` and exits with an error if Unity fails or the APK is missing.

## Release gate

Do not call an APK ready until all of these are checked:

1. Unity batch-mode build exits with code 0.
2. The APK exists and has a non-zero size.
3. Android package ID and ARM64 target are confirmed.
4. The APK installs on a physical Android device.
5. The game launches, opens the campaign, completes a battle, saves progress, and survives a relaunch.

A static repository validator is not a substitute for these device checks.


## Automated builds with GameCI

GitHub Actions workflow: `.github/workflows/glika-summoners-gameci.yml`.

The workflow:
- Runs the static project validator on every push outside `main`, pull requests targeting `main`, and manual dispatch.
- Builds an Android ARM64 IL2CPP APK using `Glika.Summoners.Editor.GlikaAndroidBuild.BuildAndroidApk`.
- Builds a Windows x64 player.
- Uploads both outputs as GitHub Actions Artifacts for 14 days.
- Uses separate Unity Library caches for Android and Windows.

### One-time GitHub setup

In repository **Settings → Secrets and variables → Actions**, add the secrets required by your Unity license:

- `UNITY_LICENSE` — contents of the activated Unity `.ulf` license file (Personal license).
- `UNITY_EMAIL` and `UNITY_PASSWORD` — Unity account credentials if required by the GameCI activation flow.

For a Professional license, use `UNITY_EMAIL`, `UNITY_PASSWORD`, and `UNITY_SERIAL` as required by GameCI instead of the Personal-license setup. Never commit license files, serials, passwords, or tokens to the repository.

After configuring secrets, push a commit to a feature branch or start the workflow manually from **Actions → GLIKA SUMMONERS — GameCI → Run workflow**.

A successful CI build confirms Unity compilation and packaging. It does not replace installation and gameplay checks on a physical Android device.
