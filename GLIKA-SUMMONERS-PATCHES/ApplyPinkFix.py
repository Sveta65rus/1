#!/usr/bin/env python3
"""Make URP activation deterministic before an Android player build.

This patch is applied only to the disposable CI copy at GLIKA-SUMMONERS-UNITY.
It leaves the protected source project unchanged.
"""
from pathlib import Path

setup_path = Path("GLIKA-SUMMONERS-UNITY/Assets/Editor/GlikaUrpProjectSetup.cs")
build_path = Path("GLIKA-SUMMONERS-UNITY/Assets/Editor/GlikaAndroidBuild.cs")

setup = setup_path.read_text(encoding="utf-8")
build = build_path.read_text(encoding="utf-8")

old_class = "internal static class GlikaUrpProjectSetup"
new_class = "public static class GlikaUrpProjectSetup"
if old_class in setup:
    setup = setup.replace(old_class, new_class, 1)
assert new_class in setup, "Could not expose URP setup class to the build entry point"

old_method = "private static void EnsurePipeline()"
new_method = "public static void EnsurePipeline()"
if old_method in setup:
    setup = setup.replace(old_method, new_method, 1)
assert new_method in setup, "Could not expose synchronous URP setup method"

call = "            GlikaUrpProjectSetup.EnsurePipeline();\n"
anchor = "            Debug.Log(\"[GLIKA] Starting Android ARM64 IL2CPP build: \" + output);\n"
if "GlikaUrpProjectSetup.EnsurePipeline();" not in build:
    assert build.count(anchor) == 1, "Android build insertion point not found exactly once"
    build = build.replace(anchor, call + anchor, 1)

assert "GlikaUrpProjectSetup.EnsurePipeline();" in build
assert build.index("GlikaUrpProjectSetup.EnsurePipeline();") < build.index("BuildPipeline.BuildPlayer(options)")
assert "GraphicsSettings.defaultRenderPipeline = pipeline;" in setup
assert "QualitySettings.renderPipeline = pipeline;" in setup

setup_path.write_text(setup, encoding="utf-8")
build_path.write_text(build, encoding="utf-8")
print("Applied synchronous URP activation before Android BuildPipeline.BuildPlayer.")
