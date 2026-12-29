#if UNITY_EDITOR
using System;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.Build;
using UnityEditor.Build.Reporting;
using UnityEngine;

namespace Glika.Summoners.Editor
{
    public static class GlikaAndroidBuild
    {
        private const string OutputPath = "../Builds/Android/GLIKA-SUMMONERS.apk";

        [MenuItem("GLIKA/Build/Android APK (ARM64)")]
        public static void BuildAndroidApk()
        {
            var scenes = EditorBuildSettings.scenes
                .Where(scene => scene.enabled)
                .Select(scene => scene.path)
                .ToArray();
            if (scenes.Length == 0)
                throw new BuildFailedException("No enabled scenes are listed in Build Settings.");

            if (!EditorUserBuildSettings.SwitchActiveBuildTarget(BuildTargetGroup.Android, BuildTarget.Android))
                throw new BuildFailedException("Unity could not switch the active build target to Android.");

            PlayerSettings.productName = "GLIKA: SUMMONERS";
            PlayerSettings.companyName = "GLIKA";
            PlayerSettings.SetApplicationIdentifier(NamedBuildTarget.Android, "com.glika.summoners");
            PlayerSettings.defaultInterfaceOrientation = UIOrientation.LandscapeLeft;
            PlayerSettings.Android.minSdkVersion = AndroidSdkVersions.AndroidApiLevel26;
            PlayerSettings.Android.targetArchitectures = AndroidArchitecture.ARM64;
            PlayerSettings.SetScriptingBackend(NamedBuildTarget.Android, ScriptingImplementation.IL2CPP);
            EditorUserBuildSettings.buildAppBundle = false;

            string projectRoot = Directory.GetParent(Application.dataPath).FullName;
            string output = Path.GetFullPath(Path.Combine(projectRoot, OutputPath));
            Directory.CreateDirectory(Path.GetDirectoryName(output));
            var options = new BuildPlayerOptions
            {
                scenes = scenes,
                locationPathName = output,
                target = BuildTarget.Android,
                options = BuildOptions.None
            };

            Debug.Log("[GLIKA] Starting Android ARM64 IL2CPP build: " + output);
            GlikaSummonersAssetFactory.EnsureStarterRosterAssets();
            AssetDatabase.SaveAssets();
            AssetDatabase.Refresh();
            BuildReport report = BuildPipeline.BuildPlayer(options);
            if (report.summary.result != BuildResult.Succeeded)
                throw new BuildFailedException("GLIKA Android build failed: " + report.summary.result +
                                               ". See the Editor log for compiler and Gradle errors.");

            Debug.Log("[GLIKA] Android APK built successfully: " + output +
                      " (" + report.summary.totalSize + " bytes).");
        }
    }
}
#endif
