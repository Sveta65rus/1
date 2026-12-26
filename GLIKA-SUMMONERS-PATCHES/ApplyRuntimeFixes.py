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

editor = root / "Assets/Editor/GlikaRuntimeShaderSetup.cs"
editor.write_text(r'''#if UNITY_EDITOR
using UnityEditor;
using UnityEngine;
namespace Glika.Summoners.Editor
{
    // A Resources material keeps URP/Lit referenced so Android does not strip it.
    [InitializeOnLoad]
    internal static class GlikaRuntimeShaderSetup
    {
        private const string Folder = "Assets/Resources";
        private const string Path = Folder + "/GLIKA_RuntimeLit.mat";
        static GlikaRuntimeShaderSetup() { EditorApplication.delayCall += Ensure; }
        private static void Ensure()
        {
            if (EditorApplication.isCompiling || EditorApplication.isUpdating)
            {
                EditorApplication.delayCall += Ensure;
                return;
            }
            if (!AssetDatabase.IsValidFolder(Folder)) AssetDatabase.CreateFolder("Assets", "Resources");
            if (AssetDatabase.LoadAssetAtPath<Material>(Path) != null) return;
            var shader = Shader.Find("Universal Render Pipeline/Lit");
            if (shader == null) { Debug.LogError("[GLIKA] URP/Lit shader missing."); return; }
            var material = new Material(shader) { name = "GLIKA Runtime Lit" };
            // Keep both the base URP/Lit pass and its emission variant in Android player data.
            material.EnableKeyword("_EMISSION");
            material.SetColor("_EmissionColor", Color.white);
            material.SetFloat("_Metallic", .2f);
            material.SetFloat("_Smoothness", .6f);
            AssetDatabase.CreateAsset(material, Path);
            AssetDatabase.SaveAssets();
            AssetDatabase.Refresh();
            Debug.Log("[GLIKA] Runtime URP/Lit material reference created.");
        }
    }
}
#endif
''', encoding="utf-8")

loc = root / "Assets/_Project/Scripts/UI/GlikaRussianLocalization.cs"
loc.write_text(r'''using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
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
        private float nextTick;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        private static void Install()
        {
            if (FindObjectOfType<GlikaRussianLocalization>() != null) return;
            var go = new GameObject("GLIKA Russian Localization");
            DontDestroyOnLoad(go);
            go.AddComponent<GlikaRussianLocalization>();
        }

        private void LateUpdate()
        {
            if (Time.unscaledTime < nextTick) return;
            nextTick = Time.unscaledTime + .2f;
            foreach (var t in FindObjectsOfType<Text>(true))
            {
                if (t == null) continue;
                t.font = Resources.GetBuiltinResource<Font>("Arial.ttf");
                t.text = Translate(t.text);
            }
            foreach (var t in FindObjectsOfType<TextMesh>(true))
            {
                if (t == null) continue;
                t.font = Resources.GetBuiltinResource<Font>("Arial.ttf");
                t.text = Translate(t.text);
            }
        }

        private static string Translate(string value)
        {
            if (string.IsNullOrEmpty(value)) return value;
            if (Exact.TryGetValue(value.Trim(), out var exact)) return exact;
            string result = value;
            foreach (var pair in Words.OrderByDescending(x => x.Key.Length))
                result = System.Text.RegularExpressions.Regex.Replace(result,
                    @"(?<![A-Za-z])" + System.Text.RegularExpressions.Regex.Escape(pair.Key) + @"(?![A-Za-z])",
                    pair.Value, System.Text.RegularExpressions.RegexOptions.IgnoreCase);
            foreach (var pair in Exact.OrderByDescending(x => x.Key.Length))
                result = System.Text.RegularExpressions.Regex.Replace(result,
                    System.Text.RegularExpressions.Regex.Escape(pair.Key), pair.Value,
                    System.Text.RegularExpressions.RegexOptions.IgnoreCase);
            return result;
        }
    }
}
''', encoding="utf-8")
print("Applied build-only fixes to the disposable Unity copy.")
