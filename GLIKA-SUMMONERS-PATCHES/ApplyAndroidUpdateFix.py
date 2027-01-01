#!/usr/bin/env python3
"""Keep local APK upgrades installable: higher versionCode, same package, stable debug key."""
from __future__ import annotations

import json
from pathlib import Path

PATCH = Path(__file__).resolve().parent
PROJECT = PATCH.parent / "GLIKA-SUMMONERS-UNITY"
VERSION_PATH = PATCH / "Data" / "AndroidVersion.json"
BUILD = PROJECT / "Assets/Editor/GlikaAndroidBuild.cs"
SETTINGS = PROJECT / "ProjectSettings/ProjectSettings.asset"


def load_version() -> dict:
    data = json.loads(VERSION_PATH.read_text(encoding="utf-8"))
    if data.get("packageName") != "com.glika.summoners":
        raise SystemExit("AndroidUpdateFix: package name must stay com.glika.summoners")
    code = int(data.get("versionCode", 0))
    if code < 2:
        raise SystemExit("AndroidUpdateFix: versionCode must be at least 2")
    name = str(data.get("versionName") or ("1.0." + str(code)))
    return {"versionCode": code, "versionName": name}


def replace_once(source: str, old: str, new: str, label: str) -> str:
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"AndroidUpdateFix: expected exactly one {label}, found {count}")
    return source.replace(old, new, 1)


if not BUILD.is_file() or not SETTINGS.is_file():
    raise SystemExit("AndroidUpdateFix: disposable Unity copy is missing")

version = load_version()
settings = SETTINGS.read_text(encoding="utf-8")
settings = settings.replace("  bundleVersion: 1.0\n", f"  bundleVersion: {version['versionName']}\n", 1)
if "AndroidBundleVersionCode:" not in settings:
    raise SystemExit("AndroidUpdateFix: AndroidBundleVersionCode is missing")
import re
settings, count = re.subn(
    r"AndroidBundleVersionCode:\s*\d+",
    f"AndroidBundleVersionCode: {version['versionCode']}",
    settings,
    count=1,
)
if count != 1:
    raise SystemExit("AndroidUpdateFix: could not set AndroidBundleVersionCode")
if "Android: com.glika.summoners" not in settings:
    settings = settings.replace(
        "  applicationIdentifier: {}\n",
        "  applicationIdentifier:\n    Android: com.glika.summoners\n",
        1,
    )
    settings = settings.replace(
        "  overrideDefaultApplicationIdentifier: 0\n",
        "  overrideDefaultApplicationIdentifier: 1\n",
        1,
    )
if "Android: com.glika.summoners" not in settings:
    raise SystemExit("AndroidUpdateFix: package com.glika.summoners is missing")
SETTINGS.write_text(settings, encoding="utf-8")

build = BUILD.read_text(encoding="utf-8")
if "AndroidUpdateFix" not in build:
    build = replace_once(
        build,
        '            PlayerSettings.SetApplicationIdentifier(NamedBuildTarget.Android, "com.glika.summoners");',
        '            PlayerSettings.SetApplicationIdentifier(NamedBuildTarget.Android, "com.glika.summoners");\n'
        "            ApplyAndroidUpdateFix();",
        "application identifier",
    )
    helper = r'''
        // AndroidUpdateFix: bump versionCode and pin the local debug key so upgrades install.
        private static void ApplyAndroidUpdateFix()
        {
            string versionPath = Path.GetFullPath(Path.Combine(Directory.GetParent(Application.dataPath).FullName, "../GLIKA-SUMMONERS-PATCHES/Data/AndroidVersion.json"));
            int versionCode = 2;
            string versionName = "1.0.2";
            if (File.Exists(versionPath))
            {
                string json = File.ReadAllText(versionPath);
                versionCode = ReadJsonInt(json, "versionCode", versionCode);
                versionName = ReadJsonString(json, "versionName", versionName);
            }
            if (versionCode < 2) versionCode = 2;
            PlayerSettings.bundleVersion = versionName;
            PlayerSettings.Android.bundleVersionCode = versionCode;

            string debugKeystore = Path.Combine(System.Environment.GetFolderPath(System.Environment.SpecialFolder.UserProfile), ".android", "debug.keystore");
            if (File.Exists(debugKeystore))
            {
                PlayerSettings.Android.useCustomKeystore = true;
                PlayerSettings.Android.keystoreName = debugKeystore;
                PlayerSettings.Android.keyaliasName = "androiddebugkey";
                PlayerSettings.Android.keystorePass = "android";
                PlayerSettings.Android.keyaliasPass = "android";
            }
            else
            {
                PlayerSettings.Android.useCustomKeystore = false;
            }

            Debug.Log("[GLIKA] Android update fix: package=com.glika.summoners versionCode=" + versionCode +
                      " versionName=" + versionName + " keystore=" + (PlayerSettings.Android.useCustomKeystore ? debugKeystore : "unity-debug"));
        }

        private static int ReadJsonInt(string json, string key, int fallback)
        {
            string marker = "\"" + key + "\"";
            int at = json.IndexOf(marker, System.StringComparison.Ordinal);
            if (at < 0) return fallback;
            int colon = json.IndexOf(':', at);
            if (colon < 0) return fallback;
            int end = colon + 1;
            while (end < json.Length && (json[end] == ' ' || json[end] == '\t')) end++;
            int start = end;
            while (end < json.Length && char.IsDigit(json[end])) end++;
            int value;
            return int.TryParse(json.Substring(start, end - start), out value) ? value : fallback;
        }

        private static string ReadJsonString(string json, string key, string fallback)
        {
            string marker = "\"" + key + "\"";
            int at = json.IndexOf(marker, System.StringComparison.Ordinal);
            if (at < 0) return fallback;
            int colon = json.IndexOf(':', at);
            int firstQuote = json.IndexOf('"', colon + 1);
            int secondQuote = firstQuote >= 0 ? json.IndexOf('"', firstQuote + 1) : -1;
            return firstQuote >= 0 && secondQuote > firstQuote ? json.Substring(firstQuote + 1, secondQuote - firstQuote - 1) : fallback;
        }

'''
    build = replace_once(
        build,
        "        [MenuItem(\"GLIKA/Build/Android APK (ARM64)\")]",
        helper + "        [MenuItem(\"GLIKA/Build/Android APK (ARM64)\")]",
        "build menu",
    )
    # After a successful build, raise versionCode so the next APK can install over this one.
    build = replace_once(
        build,
        '            Debug.Log("[GLIKA] Android APK built successfully: " + output +\n                      " (" + report.summary.totalSize + " bytes).");',
        '            BumpAndroidVersionAfterBuild();\n'
        '            Debug.Log("[GLIKA] Android APK built successfully: " + output +\n                      " (" + report.summary.totalSize + " bytes).");',
        "success log",
    )
    bump = r'''
        private static void BumpAndroidVersionAfterBuild()
        {
            string versionPath = Path.GetFullPath(Path.Combine(Directory.GetParent(Application.dataPath).FullName, "../GLIKA-SUMMONERS-PATCHES/Data/AndroidVersion.json"));
            int next = PlayerSettings.Android.bundleVersionCode + 1;
            string name = "1.0." + next;
            string json = "{\n  \"packageName\": \"com.glika.summoners\",\n  \"versionCode\": " + next + ",\n  \"versionName\": \"" + name + "\"\n}\n";
            File.WriteAllText(versionPath, json);
            Debug.Log("[GLIKA] Next Android versionCode will be " + next);
        }

'''
    build = replace_once(
        build,
        "        private static void ApplyAndroidUpdateFix()",
        bump + "        private static void ApplyAndroidUpdateFix()",
        "update helper insert",
    )
    BUILD.write_text(build, encoding="utf-8")

print(f"Android update fix installed: versionCode={version['versionCode']} versionName={version['versionName']}")
