#!/usr/bin/env python3
from pathlib import Path

root = Path("GLIKA-SUMMONERS-UNITY")
battle = root / "Assets/_Project/Scripts/Battle/BattlePrototype.cs"
s = battle.read_text(encoding="utf-8")
old = """            battleStarted = false;
            if (previousStageButton != null) previousStageButton.gameObject.SetActive(true);"""
new = """            battleStarted = false;
            // Combat actions are shown only inside an active battle.
            if (attackButton != null) attackButton.gameObject.SetActive(false);
            if (skillButton != null) skillButton.gameObject.SetActive(false);
            if (defendButton != null) defendButton.gameObject.SetActive(false);
            if (previousStageButton != null) previousStageButton.gameObject.SetActive(true);"""
assert old in s
s = s.replace(old, new, 1)
old = """            if (startStageButton != null) startStageButton.gameObject.SetActive(false);
            BuildCombatants();"""
new = """            if (startStageButton != null) startStageButton.gameObject.SetActive(false);
            if (attackButton != null) attackButton.gameObject.SetActive(true);
            if (skillButton != null) skillButton.gameObject.SetActive(true);
            if (defendButton != null) defendButton.gameObject.SetActive(true);
            BuildCombatants();"""
assert old in s
battle.write_text(s.replace(old, new, 1), encoding="utf-8")

# Replace all runtime-created shader/material instances with two retained URP resources.
guardian = root / "Assets/_Project/Scripts/Battle/GuardianVisualFactory.cs"
g = guardian.read_text(encoding="utf-8")
old = """            var shader = Shader.Find("Universal Render Pipeline/Lit") ?? Shader.Find("Standard") ?? Shader.Find("Unlit/Color");
            if (renderer != null && shader != null)
            {
                var material = new Material(shader);
                material.color = color;
                if (material.HasProperty("_Metallic"))
                    material.SetFloat("_Metallic", name.Contains("Armor") || name.Contains("Crown") ? .38f : .12f);
                if (material.HasProperty("_Smoothness"))
                    material.SetFloat("_Smoothness", name.Contains("Crystal") || name.Contains("Core") || name.Contains("Glow") ? .82f : .48f);
                bool emissive = name.Contains("Glow") || name.Contains("Core") ||
                    name.Contains("Crystal") || name.Contains("Flame") || name.Contains("Bolt") ||
                    name.Contains("Spine") || name.Contains("Beacon") || name.Contains("Rune");
                if (emissive && material.HasProperty("_EmissionColor"))
                {
                    material.EnableKeyword("_EMISSION");
                    material.SetColor("_EmissionColor", color * (name.Contains("Glow") || name.Contains("Core") ? 1.35f : .42f));
                }
                renderer.material = material;
                renderer.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.On;
                renderer.receiveShadows = true;
            }"""
new = """            if (renderer != null)
            {
                var material = Resources.Load<Material>("GLIKA_RuntimeLit");
                if (material == null)
                {
                    Debug.LogError("[GLIKA] Required Resources/GLIKA_RuntimeLit.mat is missing; renderer disabled to prevent pink materials.");
                    renderer.enabled = false;
                    return part;
                }
                renderer.sharedMaterial = material;
                var block = new MaterialPropertyBlock();
                renderer.GetPropertyBlock(block);
                block.SetColor("_BaseColor", color);
                block.SetColor("_Color", color);
                bool emissive = name.Contains("Glow") || name.Contains("Core") ||
                    name.Contains("Crystal") || name.Contains("Flame") || name.Contains("Bolt") ||
                    name.Contains("Spine") || name.Contains("Beacon") || name.Contains("Rune");
                block.SetColor("_EmissionColor", emissive ? color * (name.Contains("Glow") || name.Contains("Core") ? 1.35f : .42f) : Color.black);
                renderer.SetPropertyBlock(block);
                renderer.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.On;
                renderer.receiveShadows = true;
            }"""
assert old in g, "Guardian material block not found"
guardian.write_text(g.replace(old, new, 1), encoding="utf-8")

old = """            var shader = Shader.Find("Universal Render Pipeline/Unlit") ?? Shader.Find("Unlit/Color") ?? Shader.Find("Standard");
            if (shader != null)
            {
                renderer.material = new Material(shader);
                renderer.material.color = color;
            }"""
new = """            var material = Resources.Load<Material>("GLIKA_RuntimeUnlit");
            if (material == null)
            {
                Debug.LogError("[GLIKA] Required Resources/GLIKA_RuntimeUnlit.mat is missing; impact effect skipped.");
                Destroy(effect);
                yield break;
            }
            renderer.sharedMaterial = material;
            var impactBlock = new MaterialPropertyBlock();
            impactBlock.SetColor("_BaseColor", color);
            impactBlock.SetColor("_Color", color);
            renderer.SetPropertyBlock(impactBlock);"""
assert old in s, "Impact material block not found"
s = s.replace(old, new, 1)

old = """            var shader=Shader.Find("Universal Render Pipeline/Lit")??Shader.Find("Standard")??Shader.Find("Unlit/Color");
            if(shader!=null)
            {
                var material=new Material(shader);
                material.color=color;
                if(material.HasProperty("_Metallic")) material.SetFloat("_Metallic",.22f);
                if(material.HasProperty("_Smoothness")) material.SetFloat("_Smoothness",.68f);
                if(color.maxColorComponent>.55f && material.HasProperty("_EmissionColor"))
                {
                    material.EnableKeyword("_EMISSION");
                    material.SetColor("_EmissionColor",color*.28f);
                }
                renderer.material=material;
                renderer.shadowCastingMode=UnityEngine.Rendering.ShadowCastingMode.On;
                renderer.receiveShadows=true;
            }"""
new = """            var material=Resources.Load<Material>("GLIKA_RuntimeLit");
            if(material==null)
            {
                Debug.LogError("[GLIKA] Required Resources/GLIKA_RuntimeLit.mat is missing; renderer disabled to prevent pink materials.");
                renderer.enabled=false;
                return;
            }
            renderer.sharedMaterial=material;
            var block=new MaterialPropertyBlock();
            block.SetColor("_BaseColor",color);
            block.SetColor("_Color",color);
            block.SetColor("_EmissionColor",color.maxColorComponent>.55f?color*.28f:Color.black);
            renderer.SetPropertyBlock(block);
            renderer.shadowCastingMode=UnityEngine.Rendering.ShadowCastingMode.On;
            renderer.receiveShadows=true;"""
assert old in s, "Battle SetMaterial block not found"
s = s.replace(old, new, 1)
# Update health-bar colors through MaterialPropertyBlock instead of Renderer.material instances.
old = """            var renderer=bar.GetComponent<Renderer>();
            if(renderer!=null)
            {
                if(unit.IsAlly)
                    renderer.material.color=ratio>.5f?new Color(.12f,.9f,.38f):ratio>.25f?new Color(1f,.65f,.1f):new Color(1f,.2f,.15f);
                else
                    renderer.material.color=ratio>.5f?new Color(.92f,.16f,.2f):ratio>.25f?new Color(1f,.48f,.12f):new Color(.48f,.035f,.055f);
            }"""
new = """            var renderer=bar.GetComponent<Renderer>();
            if(renderer!=null)
            {
                Color healthColor = unit.IsAlly
                    ? (ratio>.5f?new Color(.12f,.9f,.38f):ratio>.25f?new Color(1f,.65f,.1f):new Color(1f,.2f,.15f))
                    : (ratio>.5f?new Color(.92f,.16f,.2f):ratio>.25f?new Color(1f,.48f,.12f):new Color(.48f,.035f,.055f));
                var block = new MaterialPropertyBlock();
                renderer.GetPropertyBlock(block);
                block.SetColor("_BaseColor", healthColor);
                block.SetColor("_Color", healthColor);
                renderer.SetPropertyBlock(block);
            }"""
assert old in s, "Health bar material block not found"
s = s.replace(old, new, 1)
battle.write_text(s, encoding="utf-8")

# Create or refresh retained materials; never silently keep stale/bad material assets.
editor = root / "Assets/Editor/GlikaRuntimeShaderSetup.cs"
editor.write_text(r'''#if UNITY_EDITOR
using UnityEditor;
using UnityEditor.Build;
using UnityEngine;

namespace Glika.Summoners.Editor
{
    [InitializeOnLoad]
    internal static class GlikaRuntimeShaderSetup
    {
        private const string Folder = "Assets/Resources";

        static GlikaRuntimeShaderSetup()
        {
            EditorApplication.delayCall += TryEnsureAssets;
        }

        private static void TryEnsureAssets()
        {
            try { EnsureAssets(); }
            catch (System.Exception exception)
            {
                Debug.LogError("[GLIKA] Runtime material setup failed: " + exception);
            }
        }

        // Synchronous entry point used by the build method; no delayCall race.
        public static void EnsureAssets()
        {
            if (!AssetDatabase.IsValidFolder(Folder))
                AssetDatabase.CreateFolder("Assets", "Resources");

            EnsureMaterial("GLIKA_RuntimeLit", "Universal Render Pipeline/Lit", true);
            EnsureMaterial("GLIKA_RuntimeUnlit", "Universal Render Pipeline/Unlit", false);
            AssetDatabase.SaveAssets();
            AssetDatabase.Refresh();
        }

        private static void EnsureMaterial(string name, string shaderName, bool emission)
        {
            string path = Folder + "/" + name + ".mat";
            var shader = Shader.Find(shaderName);
            if (shader == null)
                throw new BuildFailedException("[GLIKA] Required URP shader not found: " + shaderName +
                    ". Verify URP package installation and render pipeline configuration.");

            var material = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (material == null)
            {
                material = new Material(shader);
                AssetDatabase.CreateAsset(material, path);
            }
            else if (material.shader != shader)
            {
                material.shader = shader;
                EditorUtility.SetDirty(material);
            }

            material.name = name;
            if (emission)
            {
                material.EnableKeyword("_EMISSION");
                material.SetColor("_EmissionColor", Color.white);
                material.SetFloat("_Metallic", .2f);
                material.SetFloat("_Smoothness", .6f);
            }
            EditorUtility.SetDirty(material);
            Debug.Log("[GLIKA] Verified runtime material " + path + " -> " + shaderName);
        }
    }
}
#endif
''', encoding="utf-8")


loc = root / "Assets/_Project/Scripts/UI/GlikaRussianLocalization.cs"
loc.write_text(r'''using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.UI;

namespace Glika.Summoners
{
    public sealed class GlikaRussianLocalization : MonoBehaviour
    {
        private static readonly Dictionary<string, string> Exact = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase)
        {
            ["START BATTLE"]="НАЧАТЬ БОЙ", ["EQUIPMENT SHOP"]="МАГАЗИН СНАРЯЖЕНИЯ",
            ["GUARDIAN CODEX"]="КОДЕКС ХРАНИТЕЛЕЙ", ["CLOSE CODEX"]="ЗАКРЫТЬ КОДЕКС",
            ["CLOSE SHOP"]="ЗАКРЫТЬ МАГАЗИН", ["NEXT STAGE"]="СЛЕДУЮЩИЙ ЭТАП",
            ["RETURN TO CAMPAIGN"]="В КАМПАНИЮ", ["PAUSE"]="ПАУЗА", ["RESUME"]="ПРОДОЛЖИТЬ",
            ["ATTACK"]="АТАКА", ["SKILL"]="УМЕНИЕ", ["DEFEND"]="ЗАЩИТА",
            ["VICTORY"]="ПОБЕДА", ["DEFEAT"]="ПОРАЖЕНИЕ", ["RETRY"]="ПОВТОРИТЬ",
            ["BATTLE COMPLETE"]="БОЙ ЗАВЕРШЁН", ["CAMPAIGN"]="КАМПАНИЯ",
            ["CHOOSE A CAMPAIGN STAGE TO BEGIN THE SUMMONING."]="ВЫБЕРИТЕ ЭТАП КАМПАНИИ И НАЧНИТЕ ПРИЗЫВ.",
            ["TAP AN ENEMY TO SELECT A TARGET. ATTACK, USE YOUR SIGNATURE SKILL OR DEFEND."]="КОСНИТЕСЬ ВРАГА, ЧТОБЫ ВЫБРАТЬ ЦЕЛЬ. АТАКУЙТЕ, ПРИМЕНИТЕ ОСОБОЕ УМЕНИЕ ИЛИ ЗАЩИЩАЙТЕСЬ.",
            ["FIRST SIGNAL"]="ПЕРВЫЙ СИГНАЛ", ["OVERGROWN PATH"]="ЗАРОСШАЯ ТРОПА",
            ["BROKEN STONES"]="РАЗБИТЫЕ КАМНИ", ["COLD FRONT"]="ХОЛОДНЫЙ ФРОНТ",
            ["DEEPWOOD ECHO"]="ЭХО ГЛУБОКОГО ЛЕСА", ["STONEWAKE"]="КАМЕННОЕ ПРОБУЖДЕНИЕ",
            ["SHATTERED FROST"]="РАСКОЛОТЫЙ ЛЁД", ["STORM CROSSING"]="ПЕРЕПРАВА БУРИ",
            ["FROZEN RUINS"]="ЗАМЁРЗШИЕ РУИНЫ", ["VOLTAGE FIELD"]="ПОЛЕ НАПРЯЖЕНИЯ",
            ["ANCIENT GUARDIANS"]="ДРЕВНИЕ ХРАНИТЕЛИ", ["LAST STAND"]="ПОСЛЕДНИЙ РУБЕЖ",
            ["THE MATRIX SOVEREIGN"]="ВЛАДЫКА МАТРИЦЫ", ["CINDER ALPHA"]="ПЕПЕЛЬНЫЙ АЛЬФА",
            ["MOSSHEART COLOSSUS"]="КОЛОСС МОХОВОГО СЕРДЦА"
        };

        private static readonly KeyValuePair<string,string>[] Words =
        {
            new KeyValuePair<string,string>("ROUND","РАУНД"), new KeyValuePair<string,string>("CHAPTER","ГЛАВА"),
            new KeyValuePair<string,string>("STAGE","ЭТАП"), new KeyValuePair<string,string>("CLEARED","ПРОЙДЕНО"),
            new KeyValuePair<string,string>("LEVEL","УРОВЕНЬ"), new KeyValuePair<string,string>("LVL","УР."),
            new KeyValuePair<string,string>("GOLD","ЗОЛОТО"), new KeyValuePair<string,string>("XP","ОПЫТ"),
            new KeyValuePair<string,string>("TARGET","ЦЕЛЬ"), new KeyValuePair<string,string>("READY","ГОТОВ"),
            new KeyValuePair<string,string>("SHIELD","ЩИТ"), new KeyValuePair<string,string>("DAMAGE","УРОН"),
            new KeyValuePair<string,string>("FIRE","ОГОНЬ"), new KeyValuePair<string,string>("NATURE","ПРИРОДА"),
            new KeyValuePair<string,string>("EARTH","ЗЕМЛЯ"), new KeyValuePair<string,string>("ICE","ЛЁД"),
            new KeyValuePair<string,string>("ELECTRIC","ЭЛЕКТРИЧЕСТВО"), new KeyValuePair<string,string>("SPD","СКР.")
        };

        private static readonly Dictionary<string,string> Cache = new Dictionary<string,string>(StringComparer.Ordinal);
        private float nextScan;
        private const float ScanInterval = 1.25f;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        private static void Install()
        {
            if (FindObjectOfType<GlikaRussianLocalization>() != null) return;
            var go = new GameObject("GLIKA Russian Localization");
            DontDestroyOnLoad(go);
            go.AddComponent<GlikaRussianLocalization>();
        }

        private void OnEnable()
        {
            SceneManager.sceneLoaded += OnSceneLoaded;
            TranslateScene();
        }

        private void OnDisable()
        {
            SceneManager.sceneLoaded -= OnSceneLoaded;
        }

        private void OnSceneLoaded(Scene scene, LoadSceneMode mode)
        {
            nextScan = 0f;
            TranslateScene();
        }

        private void LateUpdate()
        {
            if (Time.unscaledTime < nextScan) return;
            nextScan = Time.unscaledTime + ScanInterval;
            TranslateScene();
        }

        private static void TranslateScene()
        {
            var texts = FindObjectsOfType<Text>(true);
            for (int i = 0; i < texts.Length; i++)
            {
                var item = texts[i];
                if (item != null && !string.IsNullOrEmpty(item.text))
                    item.text = Translate(item.text);
            }

            var meshes = FindObjectsOfType<TextMesh>(true);
            for (int i = 0; i < meshes.Length; i++)
            {
                var item = meshes[i];
                if (item != null && !string.IsNullOrEmpty(item.text))
                    item.text = Translate(item.text);
            }
        }

        private static string Translate(string value)
        {
            if (string.IsNullOrEmpty(value)) return value;
            if (Cache.TryGetValue(value, out var cached)) return cached;
            string result;
            if (Exact.TryGetValue(value.Trim(), out var exact))
                result = exact;
            else
            {
                result = value;
                for (int i = 0; i < Words.Length; i++)
                {
                    var pair = Words[i];
                    result = System.Text.RegularExpressions.Regex.Replace(result,
                        @"(?<![A-Za-z])" + System.Text.RegularExpressions.Regex.Escape(pair.Key) + @"(?![A-Za-z])",
                        pair.Value, System.Text.RegularExpressions.RegexOptions.IgnoreCase);
                }
                foreach (var pair in Exact)
                    result = System.Text.RegularExpressions.Regex.Replace(result,
                        System.Text.RegularExpressions.Regex.Escape(pair.Key), pair.Value,
                        System.Text.RegularExpressions.RegexOptions.IgnoreCase);
            }
            Cache[value] = result;
            return result;
        }
    }
}
''', encoding="utf-8")
# Add a hard pre-build guard so a missing or shaderless material fails before APK compilation.
android_build = root / "Assets/Editor/GlikaAndroidBuild.cs"
assert android_build.exists(), "Android build method source is missing from disposable copy"
build = android_build.read_text(encoding="utf-8")

# Ensure material assets are created synchronously before BuildPipeline starts.
if "GlikaRuntimeShaderSetup.EnsureAssets();" not in build:
    method = "        public static void BuildAndroidApk()\n        {"
    assert method in build, "Android build method marker not found"
    build = build.replace(method, method + "\n            GlikaRuntimeShaderSetup.EnsureAssets();", 1)

# Validate both Resources assets after synchronous creation.
marker = '        [MenuItem("GLIKA/Build/Android APK (ARM64)")]'
guard_method = """        private static void ValidateRuntimeMaterials()
        {
            string[] required = { "Assets/Resources/GLIKA_RuntimeLit.mat", "Assets/Resources/GLIKA_RuntimeUnlit.mat" };
            foreach (string path in required)
            {
                var material = AssetDatabase.LoadAssetAtPath<Material>(path);
                if (material == null || material.shader == null)
                    throw new BuildFailedException("[GLIKA] Missing runtime material or shader: " + path);
            }
        }

"""
assert marker in build, "Android build menu marker not found"
if "ValidateRuntimeMaterials();" not in build:
    build = build.replace(marker, guard_method + marker, 1)
    call = "            var scenes = EditorBuildSettings.scenes"
    assert call in build, "Android scene list marker not found"
    build = build.replace(call, "            ValidateRuntimeMaterials();\n" + call, 1)

android_build.write_text(build, encoding="utf-8")

# Fail fast on residual runtime material allocations or incomplete build preflight.
for target in (battle, guardian):
    code = target.read_text(encoding="utf-8")
    assert "Shader.Find(" not in code, "Runtime Shader.Find fallback remains in " + str(target)
    assert "new Material(" not in code, "Runtime material allocation remains in " + str(target)
    assert ".material" not in code, "Renderer.material instance access remains in " + str(target)

editor_code = editor.read_text(encoding="utf-8")
assert "public static void EnsureAssets()" in editor_code
assert "Universal Render Pipeline/Lit" in editor_code
assert "Universal Render Pipeline/Unlit" in editor_code
assert "throw new BuildFailedException" in editor_code

build_code = android_build.read_text(encoding="utf-8")
assert "GlikaRuntimeShaderSetup.EnsureAssets();" in build_code
assert "ValidateRuntimeMaterials();" in build_code
assert build_code.index("GlikaRuntimeShaderSetup.EnsureAssets();") < build_code.index("BuildPipeline.BuildPlayer(options)")

localization_code = loc.read_text(encoding="utf-8")
assert "Arial.ttf" not in localization_code
assert "ScanInterval = 1.25f" in localization_code
assert "SceneManager.sceneLoaded" in localization_code

print("Applied build-only fixes to the disposable Unity copy.")
