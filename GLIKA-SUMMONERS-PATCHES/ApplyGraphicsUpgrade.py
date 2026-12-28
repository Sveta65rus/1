#!/usr/bin/env python3
"""Graphics upgrade for the disposable Unity copy. Run after ApplyPinkFix.py."""
from pathlib import Path

assets = Path("GLIKA-SUMMONERS-UNITY/Assets")
editor_dir = assets / "Editor"
editor_dir.mkdir(parents=True, exist_ok=True)
battle_dir = assets / "_Project/Scripts/Battle"
battle_dir.mkdir(parents=True, exist_ok=True)

(editor_dir / "GlikaGraphicsSetup.cs").write_text(r'''#if UNITY_EDITOR
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace Glika.Summoners.Editor
{
    internal static class GlikaGraphicsSetup
    {
        public static void Ensure()
        {
            var pipeline = GraphicsSettings.defaultRenderPipeline as UniversalRenderPipelineAsset;
            if (pipeline == null)
                throw new System.InvalidOperationException("GLIKA URP pipeline was not created before graphics setup.");
            pipeline.supportsHDR = true;
            pipeline.msaaSampleCount = 4;
            pipeline.shadowDistance = 40f;
            EditorUtility.SetDirty(pipeline);

            var renderer = AssetDatabase.LoadAssetAtPath<UniversalRendererData>(
                "Assets/_Project/Rendering/GLIKA_UniversalRenderer.asset");
            if (renderer == null)
                throw new System.InvalidOperationException("GLIKA_UniversalRenderer.asset was not found.");
            var postProcessData = AssetDatabase.LoadAssetAtPath<PostProcessData>(
                "Packages/com.unity.render-pipelines.universal/Runtime/Data/PostProcessData.asset");
            if (postProcessData == null)
                throw new System.InvalidOperationException("URP PostProcessData asset was not found at the expected package path.");
            renderer.postProcessData = postProcessData;
            EditorUtility.SetDirty(renderer);

            if (!AssetDatabase.IsValidFolder("Assets/Resources"))
                AssetDatabase.CreateFolder("Assets", "Resources");
            const string path = "Assets/Resources/GLIKA_PostProfile.asset";
            AssetDatabase.DeleteAsset(path);
            var profile = ScriptableObject.CreateInstance<VolumeProfile>();
            AssetDatabase.CreateAsset(profile, path);

            var bloom = Add<Bloom>(profile);
            bloom.threshold.Override(.9f);
            bloom.intensity.Override(.8f);
            bloom.scatter.Override(.65f);
            Add<Tonemapping>(profile).mode.Override(TonemappingMode.Neutral);
            var color = Add<ColorAdjustments>(profile);
            color.postExposure.Override(.15f);
            color.contrast.Override(12f);
            color.saturation.Override(12f);
            var vignette = Add<Vignette>(profile);
            vignette.intensity.Override(.26f);
            vignette.smoothness.Override(.5f);

            EditorUtility.SetDirty(profile);
            AssetDatabase.SaveAssets();
        }

        private static T Add<T>(VolumeProfile profile) where T : VolumeComponent
        {
            var component = profile.Add<T>(false);
            AssetDatabase.AddObjectToAsset(component, profile);
            return component;
        }
    }
}
#endif
''', encoding="utf-8")

(battle_dir / "GlikaGraphicsEnhancer.cs").write_text(r'''using System.Collections;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace Glika.Summoners
{
    public sealed class GlikaGraphicsEnhancer : MonoBehaviour
    {
        private const int Count = 28;
        private readonly Transform[] motes = new Transform[Count];

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        private static void Install()
        {
            var go = new GameObject("GLIKA Graphics");
            DontDestroyOnLoad(go);
            go.AddComponent<GlikaGraphicsEnhancer>();
        }

        private IEnumerator Start()
        {
            Application.targetFrameRate = 60;
            var volume = gameObject.AddComponent<Volume>();
            volume.isGlobal = true;
            volume.sharedProfile = Resources.Load<VolumeProfile>("GLIKA_PostProfile");
            if (volume.sharedProfile == null)
                Debug.LogError("GLIKA post-processing profile GLIKA_PostProfile is missing from Resources.");

            var material = Resources.Load<Material>("GLIKA_RuntimeUnlit");
            if (material == null)
                Debug.LogError("GLIKA runtime material GLIKA_RuntimeUnlit is missing from Resources.");
            var block = new MaterialPropertyBlock();
            block.SetColor("_BaseColor", new Color(.5f, 1.8f, 1.1f));
            for (int i = 0; i < Count && material != null; i++)
            {
                var mote = GameObject.CreatePrimitive(PrimitiveType.Sphere);
                Destroy(mote.GetComponent<Collider>());
                mote.transform.SetParent(transform, false);
                mote.transform.localScale = Vector3.one * Random.Range(.025f, .06f);
                mote.transform.position = new Vector3(Random.Range(-8f, 8f), Random.Range(0f, 3f), Random.Range(-4.5f, 4.5f));
                var r = mote.GetComponent<Renderer>();
                r.sharedMaterial = material;
                r.SetPropertyBlock(block);
                r.shadowCastingMode = ShadowCastingMode.Off;
                motes[i] = mote.transform;
            }

            var wait = new WaitForSeconds(.5f);
            while (true)
            {
                yield return wait;
                var cam = Camera.main;
                if (cam == null) continue;
                cam.allowHDR = true;
                var additional = cam.GetComponent<UniversalAdditionalCameraData>();
                if (additional == null)
                    additional = cam.gameObject.AddComponent<UniversalAdditionalCameraData>();
                additional.renderPostProcessing = volume.sharedProfile != null;
                float distance = cam.transform.position.magnitude;
                RenderSettings.fog = true;
                RenderSettings.fogMode = FogMode.Linear;
                RenderSettings.fogColor = cam.backgroundColor;
                RenderSettings.fogStartDistance = distance;
                RenderSettings.fogEndDistance = distance + 22f;
                RenderSettings.ambientMode = AmbientMode.Trilight;
                RenderSettings.ambientSkyColor = new Color(.45f, .58f, .68f);
                RenderSettings.ambientEquatorColor = new Color(.28f, .36f, .38f);
                RenderSettings.ambientGroundColor = new Color(.12f, .14f, .13f);
            }
        }

        // Subtle orbit is intentional; verify battle framing in Unity before shipping.
        private void LateUpdate()
        {
            var cam = Camera.main;
            if (cam == null) return;
            float yaw = Mathf.Sin(Time.unscaledTime * .25f) * 10f;
            var rotation = Quaternion.Euler(28f, yaw, 0f);
            float distance = cam.aspect < 1f ? 19.5f : 17f;
            cam.transform.SetPositionAndRotation(
                new Vector3(0f, .6f, .3f) - rotation * Vector3.forward * distance, rotation);
            cam.fieldOfView = 46f;
        }

        private void Update()
        {
            foreach (var mote in motes)
            {
                if (mote == null) continue;
                var p = mote.position;
                p.y += Time.deltaTime * .25f;
                if (p.y > 3.2f) p.y = 0f;
                mote.position = p;
            }
        }
    }
}
''', encoding="utf-8")

build = editor_dir / "GlikaAndroidBuild.cs"
if not build.is_file():
    raise SystemExit("GlikaAndroidBuild.cs not found in disposable Unity copy.")
b = build.read_text(encoding="utf-8")
marker = "            GlikaRuntimeShaderSetup.EnsureAssets();"
assert b.count(marker) == 1, "Run ApplyRuntimeFixes.py first; expected runtime shader setup marker exactly once."
call = "            GlikaGraphicsSetup.Ensure();"
if call not in b:
    build.write_text(b.replace(marker, marker + "\n" + call, 1), encoding="utf-8")
print("Applied guarded URP profile and runtime arena graphics enhancer.")
