# GLIKA: SUMMONERS — Unity project

Offline-first, turn-based creature RPG for Android in landscape orientation. The active implementation is on the `feature/glika-summoners-unity` branch.

## Implemented in source

- 15 campaign stages across Emerald Valley, Deepwood and Frozen Ruins.
- Five guardians: IGNIS, SHIP, BRUM, FROST and VOLT; five enemy archetypes and three named bosses.
- Five-versus-five turn queue, enemy targeting AI, target selection, Attack, signature Skills and Defend.
- Elemental strengths and resistances, damage-over-time, freeze, stun, shields and cooldowns.
- Boss signature abilities, stage-scaled enemy stats and region-specific procedural battle arenas.
- Procedural guardian silhouettes, boss armour/crowns, idle movement, strike and hit reactions, elemental impacts and floating combat numbers.
- Campaign rewards, summoner and guardian XP/levels, equipment inventory/shop, seven achievements and a guardian codex.
- Versioned local JSON save with temporary-file replacement, backup copy and automatic backup recovery.
- Stage preview shows enemy line-up, boss and first-clear reward.
- In-battle pause overlay with resume and safe return to campaign selection.

## Open locally

1. Open the `GLIKA-SUMMONERS-UNITY` folder in Unity Hub with **Unity 6.3.0f1**.
2. Allow Package Manager to resolve the packages in `Packages/manifest.json`.
3. Open `Assets/_Project/Scenes/Battle.unity`.
4. Enter Play Mode. The battle arena, camera, HUD and combatants are assembled at runtime.
5. For an automated Android ARM64 IL2CPP APK build on Windows, run `powershell -ExecutionPolicy Bypass -File .\\Build-Android.ps1` from this project folder. The output is `Build/Android/GLIKA-SUMMONERS.apk`; inspect `Build/Android/build.log` if Unity reports a failure. You can also use **GLIKA → Build → Android APK (ARM64)** inside the Editor.

The Editor menu **GLIKA → Summoners → Create Starter Roster** creates the starter ScriptableObject assets. The current battle controller still uses its own runtime roster and skill logic; those ScriptableObjects are not yet the runtime source of truth.

## Verification — read before release

GitLab CI validates project metadata, GUID references, C# syntax and source-level regression assertions. **It does not compile against the Unity Editor assemblies, resolve packages inside Unity, run Play Mode, or build an APK.**

The project has not yet been verified in Unity Editor or on an Android device. The visual creatures and arenas are procedural primitive-based prototypes, not final authored 3D meshes, skeletal rigs or production animation clips. Do not treat this branch as a release-ready APK.

## Documentation

- [Roadmap](Documentation/ROADMAP.md)
- [Combat rules](Documentation/COMBAT_RULES.md)
- [Progression implementation](Documentation/PROGRESSION_DESIGN.md)
