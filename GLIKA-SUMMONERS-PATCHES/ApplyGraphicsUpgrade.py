#!/usr/bin/env python3
"""Apply the GLIKA arena graphics upgrade to the disposable CI Unity project copy."""
from pathlib import Path

path = Path("GLIKA-SUMMONERS-UNITY/Assets/_Project/Scripts/Battle/BattlePrototype.cs")
source = path.read_text(encoding="utf-8")

for using_line in (
    "using UnityEngine.Rendering;\n",
    "using UnityEngine.Rendering.Universal;\n",
):
    if using_line not in source:
        marker = "using UnityEngine;\n"
        assert marker in source, "UnityEngine using marker not found"
        source = source.replace(marker, marker + using_line, 1)

start_marker = "            BuildArena(); BuildCamera(); BuildHud();"
if "ConfigureArenaGraphics();" not in source:
    assert source.count(start_marker) == 1, "BattlePrototype Start setup marker not found exactly once"
    source = source.replace(
        start_marker,
        "            BuildArena(); BuildCamera(); ConfigureArenaGraphics(); BuildHud();",
        1,
    )

method_marker = "        private void PauseBattle()"
method = r"""
        // Runtime URP post-processing and atmospheric effects for the battle arena.
        private void ConfigureArenaGraphics()
        {
            Application.targetFrameRate = 60;
            QualitySettings.vSyncCount = 0;
            QualitySettings.antiAliasing = 2;

            var camera = Camera.main;
            if (camera != null)
            {
                camera.allowMSAA = true;
                var additionalCameraData = camera.GetComponent<UniversalAdditionalCameraData>();
                if (additionalCameraData == null)
                    additionalCameraData = camera.gameObject.AddComponent<UniversalAdditionalCameraData>();
                additionalCameraData.renderPostProcessing = true;
                additionalCameraData.antialiasing = AntialiasingMode.FastApproximateAntialiasing;
            }

            RenderSettings.fog = true;
            RenderSettings.fogMode = FogMode.Linear;
            RenderSettings.fogColor = new Color(0.055f, 0.105f, 0.095f, 1f);
            RenderSettings.fogStartDistance = 13f;
            RenderSettings.fogEndDistance = 42f;
            RenderSettings.ambientIntensity = 1.05f;

            var volumeObject = GameObject.Find("GLIKA Arena Post Processing");
            if (volumeObject == null)
                volumeObject = new GameObject("GLIKA Arena Post Processing");
            var volume = volumeObject.GetComponent<Volume>();
            if (volume == null) volume = volumeObject.AddComponent<Volume>();
            volume.isGlobal = true;
            volume.priority = 5f;
            if (volume.sharedProfile == null)
                volume.sharedProfile = ScriptableObject.CreateInstance<VolumeProfile>();
            var profile = volume.sharedProfile;

            Bloom bloom;
            if (!profile.TryGet(out bloom)) bloom = profile.Add<Bloom>(true);
            bloom.active = true;
            bloom.threshold.Override(1.05f);
            bloom.intensity.Override(0.65f);
            bloom.scatter.Override(0.62f);

            ColorAdjustments color;
            if (!profile.TryGet(out color)) color = profile.Add<ColorAdjustments>(true);
            color.active = true;
            color.postExposure.Override(0.05f);
            color.contrast.Override(12f);
            color.saturation.Override(18f);

            Vignette vignette;
            if (!profile.TryGet(out vignette)) vignette = profile.Add<Vignette>(true);
            vignette.active = true;
            vignette.color.Override(new Color(0.012f, 0.025f, 0.022f, 1f));
            vignette.intensity.Override(0.22f);
            vignette.smoothness.Override(0.72f);

            Tonemapping tonemapping;
            if (!profile.TryGet(out tonemapping)) tonemapping = profile.Add<Tonemapping>(true);
            tonemapping.active = true;
            tonemapping.mode.Override(TonemappingMode.ACES);

            if (GameObject.Find("GLIKA Arena Glow Particles") == null)
            {
                var particlesObject = new GameObject("GLIKA Arena Glow Particles");
                particlesObject.transform.position = new Vector3(0f, 1.4f, 0f);
                var particles = particlesObject.AddComponent<ParticleSystem>();
                var main = particles.main;
                main.loop = true;
                main.duration = 12f;
                main.startLifetime = new ParticleSystem.MinMaxCurve(3.5f, 6f);
                main.startSpeed = new ParticleSystem.MinMaxCurve(0.08f, 0.28f);
                main.startSize = new ParticleSystem.MinMaxCurve(0.035f, 0.09f);
                main.maxParticles = 90;
                main.simulationSpace = ParticleSystemSimulationSpace.World;
                main.startColor = new Color(0.35f, 1f, 0.72f, 0.72f);
                var emission = particles.emission;
                emission.rateOverTime = 8f;
                var shape = particles.shape;
                shape.shapeType = ParticleSystemShapeType.Box;
                shape.scale = new Vector3(15f, 2.2f, 8f);
                var velocity = particles.velocityOverLifetime;
                velocity.enabled = true;
                velocity.y = new ParticleSystem.MinMaxCurve(0.08f, 0.22f);
                var renderer = particles.GetComponent<ParticleSystemRenderer>();
                renderer.renderMode = ParticleSystemRenderMode.Billboard;
                renderer.sortingFudge = 1f;
                particles.Play();
            }
        }

"""
if "private void ConfigureArenaGraphics()" not in source:
    assert source.count(method_marker) == 1, "BattlePrototype insertion point not found exactly once"
    source = source.replace(method_marker, method + method_marker, 1)

required = (
    "ConfigureArenaGraphics();",
    "bloom.intensity.Override(0.65f);",
    "vignette.intensity.Override(0.22f);",
    "AntialiasingMode.FastApproximateAntialiasing",
    "RenderSettings.fog = true;",
    "GLIKA Arena Glow Particles",
    "Application.targetFrameRate = 60;",
)
for token in required:
    assert token in source, f"Graphics upgrade missing expected setting: {token}"

path.write_text(source, encoding="utf-8")
print("Applied URP bloom, color grading, vignette, FXAA/MSAA, arena fog and floating particles.")
