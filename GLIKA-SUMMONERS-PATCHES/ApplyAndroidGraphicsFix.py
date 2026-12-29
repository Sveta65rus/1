#!/usr/bin/env python3
"""Reduce Android shader compilation pressure in the disposable CI project copy."""
from pathlib import Path

path = Path("GLIKA-SUMMONERS-UNITY/Assets/Editor/GlikaAndroidBuild.cs")
source = path.read_text(encoding="utf-8")

using_marker = "using UnityEngine;\n"
if "using UnityEngine.Rendering;" not in source:
    assert using_marker in source, "UnityEngine using marker not found"
    source = source.replace(using_marker, using_marker + "using UnityEngine.Rendering;\n", 1)

target_marker = "            PlayerSettings.Android.targetArchitectures = AndroidArchitecture.ARM64;\n"
insert = (
    target_marker
    + "            // GLES3 only: avoid compiling the duplicate Vulkan shader variant set in CI.\n"
    + "            PlayerSettings.SetUseDefaultGraphicsAPIs(BuildTarget.Android, false);\n"
    + "            PlayerSettings.SetGraphicsAPIs(BuildTarget.Android, new[] { GraphicsDeviceType.OpenGLES3 });\n"
)
if "GraphicsDeviceType.OpenGLES3" not in source:
    assert source.count(target_marker) == 1, "Android architecture setting marker not found exactly once"
    source = source.replace(target_marker, insert, 1)

assert "PlayerSettings.SetUseDefaultGraphicsAPIs(BuildTarget.Android, false);" in source
assert "PlayerSettings.SetGraphicsAPIs(BuildTarget.Android, new[] { GraphicsDeviceType.OpenGLES3 });" in source
assert "AndroidArchitecture.ARM64" in source
path.write_text(source, encoding="utf-8")
print("Applied Android GLES3-only shader compilation settings to disposable Unity copy.")
