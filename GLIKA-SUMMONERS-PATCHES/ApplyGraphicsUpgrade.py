#!/usr/bin/env python3
"""Graphics upgrade for the disposable Unity copy. Run after ApplyPinkFix.py."""
from pathlib import Path

assets = Path("GLIKA-SUMMONERS-UNITY/Assets")

(assets / "Editor/GlikaGraphicsSetup.cs").write_text(r'''#if UNITY_EDITOR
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
            var pipeline = (UniversalRenderPipelineAsset)GraphicsSettings.defaultRenderPipeline;
            pipeline.supportsHDR = true;
            pipeline.msaaSampleCount = 4;
            pipeline.shadowDistance = 40f;
            EditorUtility.SetDirty(pipeline);

            var renderer = AssetDatabase.LoadAssetAtPath<UniversalRendererData>(
                "Assets/_Project/Rendering/GLIKA_UniversalRenderer.asset");
            renderer.postProcessData = AssetDatabase.LoadAssetAtPath<PostProcessData>(
                "Packages/com.unity.render-pipelines.universal/Runtime/Data/PostProcessData.asset");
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

(assets / "_Project/Scripts/Battle/GlikaGraphicsEnhancer.cs").write_text(r'''using System.Collections;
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

            var material = Resources.Load<Material>("GLIKA_RuntimeUnlit");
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
                cam.GetUniversalAdditionalCameraData().renderPostProcessing = true;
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

        // Lower, closer camera with a slow orbit: parallax shows the depth of the arena.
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

build = assets / "Editor/GlikaAndroidBuild.cs"
b = build.read_text(encoding="utf-8")
marker = "            GlikaRuntimeShaderSetup.EnsureAssets();"
assert b.count(marker) == 1, "Run the earlier patches first"
build.write_text(b.replace(marker, marker + "\n            GlikaGraphicsSetup.Ensure();"), encoding="utf-8")
print("Applied graphics upgrade.")

# ---- Buttons and remaining Russian text ----
def swap(path, old, new):
    text = path.read_text(encoding="utf-8")
    assert text.count(old) == 1, f"{path.name}: expected one match for {old[:60]!r}"
    path.write_text(text.replace(old, new), encoding="utf-8")

(assets / "_Project/Scripts/UI/GlikaButtonStyle.cs").write_text(r'''using UnityEngine;
using UnityEngine.UI;

namespace Glika.Summoners
{
    public static class GlikaButtonStyle
    {
        private static Sprite sprite;

        public static void Apply(Button button, Text label, string caption)
        {
            var image = (Image)button.targetGraphic;
            image.sprite = sprite != null ? sprite : sprite = Rounded();
            image.type = Image.Type.Sliced;
            image.color = caption == "АТАКА" ? new Color(.78f, .2f, .16f) :
                caption == "УМЕНИЕ" ? new Color(.46f, .24f, .78f) :
                caption == "ЗАЩИТА" ? new Color(.14f, .42f, .76f) : new Color(.07f, .46f, .32f);

            var rect = (RectTransform)button.transform;
            bool combat = caption == "АТАКА" || caption == "УМЕНИЕ" || caption == "ЗАЩИТА";
            if (combat) rect.sizeDelta = new Vector2(270f, 118f);

            label.color = Color.white;
            label.fontStyle = FontStyle.Bold;
            label.resizeTextForBestFit = true;
            label.resizeTextMinSize = 14;
            label.resizeTextMaxSize = 30;
            label.rectTransform.offsetMin = new Vector2(12f, 8f);
            label.rectTransform.offsetMax = new Vector2(-12f, -8f);
            label.gameObject.AddComponent<Shadow>().effectDistance = new Vector2(2f, -2f);
        }

        // White rounded rectangle with a light top and a bright border; Image.color tints it.
        private static Sprite Rounded()
        {
            const int size = 64;
            const float radius = 18f;
            var texture = new Texture2D(size, size, TextureFormat.RGBA32, false);
            texture.wrapMode = TextureWrapMode.Clamp;
            for (int y = 0; y < size; y++)
            for (int x = 0; x < size; x++)
            {
                float dx = Mathf.Max(radius - x - .5f, x + .5f - (size - radius), 0f);
                float dy = Mathf.Max(radius - y - .5f, y + .5f - (size - radius), 0f);
                float edge = radius - Mathf.Sqrt(dx * dx + dy * dy);
                edge = Mathf.Min(edge, x + .5f, y + .5f, size - x - .5f, size - y - .5f);
                float shade = edge < 3f ? 1f : Mathf.Lerp(.55f, .85f, y / (float)size);
                texture.SetPixel(x, y, new Color(shade, shade, shade, Mathf.Clamp01(edge)));
            }
            texture.Apply();
            return Sprite.Create(texture, new Rect(0, 0, size, size), new Vector2(.5f, .5f), 100f, 0,
                SpriteMeshType.FullRect, new Vector4(20, 20, 20, 20));
        }
    }
}
''', encoding="utf-8")

battle = assets / "_Project/Scripts/Battle/BattlePrototype.cs"
swap(battle, "text.alignment=TextAnchor.MiddleCenter;text.color=new Color(.5f,1,.72f);",
     "text.alignment=TextAnchor.MiddleCenter;GlikaButtonStyle.Apply(button,text,text.text);")
swap(battle, 'if(label!=null)label.text="АТАКА";',
     'if(label!=null)label.text="АТАКА\\n<size=18>удар по врагу</size>";')
swap(battle, 'if(label!=null)label.text="ЗАЩИТА";',
     'if(label!=null)label.text="ЗАЩИТА\\n<size=18>меньше урона</size>";')
swap(battle, '''SkillName(active.Name)+(active.Cooldown>0?"  //  ПЕРЕЗАРЯДКА "+active.Cooldown:""));''',
     '''SkillName(active.Name))+(active.Cooldown>0?"\\n<size=18>ждать ходов: "+active.Cooldown+"</size>":"\\n<size=18>особое умение</size>");''')

words = {
    "unleashes ": "применяет умение — ", " skill on ": " против: ",
    "IGNIS": "ИГНИС", "SHIP": "ШИП", "BRUM": "БРУМ", "FROST": "ФРОСТ", "VOLT": "ВОЛЬТ",
    "CINDER": "ПЕПЕЛ", "MOSS": "МОХ", "BASALT": "БАЗАЛЬТ", "GLACIER": "ЛЕДНИК", "SPARK": "ИСКРА",
    "GOLD": "ЗОЛОТО", "XP": "ОПЫТ", "LVL": "УР.",
    " attacks ": " атакует: ", " strikes ": " бьёт: ", " scorches ": " опаляет: ",
    " overloads ": " бьёт током: ", " for ": " — ", " damage": " урона",
    " shield absorbed).": " поглощено щитом).", " uses ": " применяет ", " on ": " против: ",
    " gains ": " получает ", " ATK for ": " к атаке на ",
    " is burning for ": " горит, ходов: ", " is unnecessary — all living allies are at full health.":
    " не нужно: все союзники здоровы.", "Ally selected: ": "Выбран союзник: ",
}
loc = assets / "_Project/Scripts/UI/GlikaRussianLocalization.cs"
existing = loc.read_text(encoding="utf-8").lower()
entries = "".join(f'            ["{k}"]="{v}",\n' for k, v in words.items()
                  if f'["{k.lower()}"]=' not in existing)
swap(loc, '            ["START BATTLE"]="НАЧАТЬ БОЙ",\n',
     '            ["START BATTLE"]="НАЧАТЬ БОЙ",\n' + entries)
print("Applied buttons and Russian text.")

# ---- Start menu, summon scrolls, squad of summoned heroes ----
(assets / "_Project/Scripts/UI/GlikaMenu.cs").write_text(r'''using System.Linq;
using UnityEngine;
using UnityEngine.UI;

namespace Glika.Summoners
{
    public static class GlikaHeroes
    {
        public static readonly string[] Ids = { "IGNIS", "SHIP", "BRUM", "FROST", "VOLT" };
        public static readonly string[] Names = { "ИГНИС", "ШИП", "БРУМ", "ФРОСТ", "ВОЛЬТ" };
        private static readonly string[] Rarity = { "", "Обычный", "Необычный", "Редкий", "Эпический", "Легендарный" };

        public static int Stars(string id) => PlayerPrefs.GetInt("glika_stars_" + id, 0);
        public static bool Owned(string id) => Stars(id) > 0;
        public static float Bonus(string id) => 1f + .08f * Mathf.Max(0, Stars(id) - 1);
        public static bool StarterDone => Ids.Any(Owned);
        private static int Used => PlayerPrefs.GetInt("glika_scrolls_used", 0);
        // Three free scrolls, then one for every newly cleared stage.
        public static int Scrolls => Mathf.Max(0, 3 + CampaignProgress.HighestCompletedStage - Used);

        public static string Summon()
        {
            bool starter = !StarterDone;
            if (!starter && Scrolls <= 0) return "Свитков нет. Пройдите новый этап, чтобы получить свиток.";

            int stars = 3;
            if (!starter)
            {
                int roll = Random.Range(0, 1000);
                stars = roll < 550 ? 1 : roll < 830 ? 2 : roll < 950 ? 3 : roll < 995 ? 4 : 5;
            }
            // The first two scrolls always bring a new hero, so the squad has three fighters.
            var pool = Ids.Count(Owned) < 3 ? Ids.Where(x => !Owned(x)).ToArray() : Ids;
            string id = pool[Random.Range(0, pool.Length)];
            bool duplicate = Owned(id);

            if (!starter) PlayerPrefs.SetInt("glika_scrolls_used", Used + 1);
            PlayerPrefs.SetInt("glika_stars_" + id, Mathf.Max(stars, Stars(id)));
            PlayerPrefs.SetInt("glika_copies_" + id, PlayerPrefs.GetInt("glika_copies_" + id, 0) + 1);
            if (duplicate) PlayerPrefs.SetInt("glika_shards_" + id, PlayerPrefs.GetInt("glika_shards_" + id, 0) + 5 * stars);
            PlayerPrefs.Save();

            return Names[System.Array.IndexOf(Ids, id)] + "\n" + new string('★', stars) + "  " + Rarity[stars] +
                (duplicate ? "\nПовтор: +" + 5 * stars + " осколков" : "\nНовый боец в отряде!");
        }

        public static string Squad() => string.Join("\n\n", Ids.Select((id, i) => !Owned(id)
            ? "???  —  ещё не призван"
            : Names[i] + "  " + new string('★', Stars(id)) + "   копий: " + PlayerPrefs.GetInt("glika_copies_" + id) +
              "   осколков: " + PlayerPrefs.GetInt("glika_shards_" + id)));
    }

    public sealed class GlikaMenu : MonoBehaviour
    {
        private static GlikaMenu instance;
        private GameObject panel, home;
        private Text title, body;
        private Button play, summon, squad, back;

        public static void Show()
        {
            if (instance == null) instance = new GameObject("GLIKA Menu").AddComponent<GlikaMenu>().Build();
            instance.Main();
        }

        public static void SetHomeButton(bool visible)
        {
            if (instance != null) instance.home.SetActive(visible && !instance.panel.activeSelf);
        }

        private GlikaMenu Build()
        {
            var canvas = gameObject.AddComponent<Canvas>();
            canvas.renderMode = RenderMode.ScreenSpaceOverlay;
            canvas.sortingOrder = 100;
            var scaler = gameObject.AddComponent<CanvasScaler>();
            scaler.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
            scaler.referenceResolution = new Vector2(1920, 1080);
            scaler.matchWidthOrHeight = .5f;
            gameObject.AddComponent<GraphicRaycaster>();

            panel = new GameObject("Panel");
            panel.transform.SetParent(transform, false);
            var rect = panel.AddComponent<RectTransform>();
            rect.anchorMin = Vector2.zero; rect.anchorMax = Vector2.one;
            rect.offsetMin = rect.offsetMax = Vector2.zero;
            panel.AddComponent<Image>().color = new Color(.02f, .05f, .08f, .96f);

            title = Label(panel.transform, new Vector2(.5f, .87f), new Vector2(1000, 130), 72);
            body = Label(panel.transform, new Vector2(.5f, .60f), new Vector2(1000, 420), 40);
            play = Make(panel.transform, "В БОЙ", .32f, () => { panel.SetActive(false); home.SetActive(true); });
            summon = Make(panel.transform, "ПРИЗЫВ", .21f, Scroll);
            squad = Make(panel.transform, "МОЙ ОТРЯД", .10f, () => Page("МОЙ ОТРЯД", GlikaHeroes.Squad()));
            back = Make(panel.transform, "НАЗАД", .10f, Main);
            home = Make(transform, "МЕНЮ", .92f, Main).gameObject;
            var homeRect = (RectTransform)home.transform;
            homeRect.anchorMin = homeRect.anchorMax = new Vector2(.90f, .84f);
            homeRect.sizeDelta = new Vector2(200, 70);
            return this;
        }

        private void Main()
        {
            panel.SetActive(true); home.SetActive(false);
            title.text = "GLIKA: ПРИЗЫВАТЕЛИ";
            bool ready = GlikaHeroes.StarterDone;
            body.text = ready ? "Свитков призыва: " + GlikaHeroes.Scrolls
                              : "Откройте стартовый свиток,\nчтобы получить первого редкого бойца.";
            play.gameObject.SetActive(ready);
            summon.gameObject.SetActive(true);
            squad.gameObject.SetActive(ready);
            back.gameObject.SetActive(false);
        }

        private void Scroll()
        {
            string result = GlikaHeroes.Summon();
            Page("СВИТОК ПРИЗЫВА", result);
            summon.gameObject.SetActive(GlikaHeroes.Scrolls > 0);
        }

        private void Page(string header, string text)
        {
            title.text = header; body.text = text;
            play.gameObject.SetActive(false);
            squad.gameObject.SetActive(false);
            summon.gameObject.SetActive(false);
            back.gameObject.SetActive(true);
        }

        private static Text Label(Transform parent, Vector2 anchor, Vector2 size, int fontSize)
        {
            var go = new GameObject("Text");
            go.transform.SetParent(parent, false);
            var rect = go.AddComponent<RectTransform>();
            rect.anchorMin = rect.anchorMax = anchor; rect.sizeDelta = size;
            var text = go.AddComponent<Text>();
            text.font = Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");
            text.fontSize = fontSize; text.alignment = TextAnchor.MiddleCenter; text.color = Color.white;
            return text;
        }

        private static Button Make(Transform parent, string caption, float y, System.Action action)
        {
            var go = new GameObject(caption);
            go.transform.SetParent(parent, false);
            var rect = go.AddComponent<RectTransform>();
            rect.anchorMin = rect.anchorMax = new Vector2(.5f, y); rect.sizeDelta = new Vector2(460, 100);
            var image = go.AddComponent<Image>();
            var button = go.AddComponent<Button>();
            button.targetGraphic = image;
            button.onClick.AddListener(() => action());
            var label = Label(go.transform, new Vector2(.5f, .5f), new Vector2(460, 100), 30);
            label.rectTransform.anchorMin = Vector2.zero; label.rectTransform.anchorMax = Vector2.one;
            label.text = caption;
            GlikaButtonStyle.Apply(button, label, caption);
            return button;
        }
    }
}
''', encoding="utf-8")

swap(battle, "            ShowStageSelection();\n        }\n\n        private void PauseBattle()",
     "            ShowStageSelection();\n            GlikaMenu.Show();\n        }\n\n        private void PauseBattle()")
swap(battle, "            if(statusText==null)return;\n",
     "            if(statusText==null)return;\n            GlikaMenu.SetHomeButton(!battleStarted && !shopOpen && !collectionOpen);\n")
swap(battle, "allies.Add(CreateCombatant(spec, true, i));",
     "if (GlikaHeroes.Owned(PlayerRoster[i].Name)) allies.Add(Boost(CreateCombatant(spec, true, i)));")
swap(battle, "allies.Add(CreateCombatant(PlayerRoster[i], true, i));",
     "if (GlikaHeroes.Owned(PlayerRoster[i].Name)) allies.Add(Boost(CreateCombatant(PlayerRoster[i], true, i)));")
swap(battle, "        private void BuildCombatants()\n", '''        private static Combatant Boost(Combatant unit)
        {
            float bonus = GlikaHeroes.Bonus(unit.Name);
            unit.MaxHp = Mathf.RoundToInt(unit.MaxHp * bonus);
            unit.Hp = unit.MaxHp;
            unit.Attack = Mathf.RoundToInt(unit.Attack * bonus);
            return unit;
        }

        private void BuildCombatants()
''')
print("Applied menu and summoning.")

# ---- Safety corrections for the latest user-provided implementation ----
# URP must be activated before the graphics assets are configured.
build = assets / "Editor/GlikaAndroidBuild.cs"
source = build.read_text(encoding="utf-8")
graphics_call = "            GlikaGraphicsSetup.Ensure();"
source = source.replace(graphics_call + "\n", "")
urp_call = "            GlikaUrpProjectSetup.EnsurePipeline();"
assert source.count(urp_call) == 1, "URP setup call must exist exactly once before graphics setup"
source = source.replace(urp_call, urp_call + "\n" + graphics_call, 1)
build.write_text(source, encoding="utf-8")

# Preserve saved health percentage and key star bonuses by stable CreatureId.
swap(battle, '''            float bonus = GlikaHeroes.Bonus(unit.Name);
            unit.MaxHp = Mathf.RoundToInt(unit.MaxHp * bonus);
            unit.Hp = unit.MaxHp;''',
     '''            float healthRatio = unit.MaxHp > 0 ? (float)unit.Hp / unit.MaxHp : 1f;
            float bonus = GlikaHeroes.Bonus(unit.CreatureId);
            unit.MaxHp = Mathf.RoundToInt(unit.MaxHp * bonus);
            unit.Hp = Mathf.Clamp(Mathf.RoundToInt(unit.MaxHp * healthRatio), 1, unit.MaxHp);''')

# Guard button references and avoid adding duplicate Shadow components.
style_path = assets / "_Project/Scripts/UI/GlikaButtonStyle.cs"
style = style_path.read_text(encoding="utf-8")
old = "        {\n            var image = (Image)button.targetGraphic;"
new = "        {\n            if (button == null || label == null) return;\n            var image = button.targetGraphic as Image;\n            if (image == null) { image = button.GetComponent<Image>(); if (image == null) return; button.targetGraphic = image; }"
assert style.count(old) == 1, "Button style guard insertion point not found"
style = style.replace(old, new, 1)
old = "            label.gameObject.AddComponent<Shadow>().effectDistance = new Vector2(2f, -2f);"
new = "            var shadow = label.GetComponent<Shadow>();\n            if (shadow == null) shadow = label.gameObject.AddComponent<Shadow>();\n            shadow.effectDistance = new Vector2(2f, -2f);"
assert style.count(old) == 1, "Button shadow insertion point not found"
style_path.write_text(style.replace(old, new, 1), encoding="utf-8")

# Fail early if the expected URP pipeline, renderer or post-process data is absent.
graphics_path = assets / "Editor/GlikaGraphicsSetup.cs"
graphics = graphics_path.read_text(encoding="utf-8")
old = "            var pipeline = (UniversalRenderPipelineAsset)GraphicsSettings.defaultRenderPipeline;"
new = "            var pipeline = GraphicsSettings.defaultRenderPipeline as UniversalRenderPipelineAsset;\n            if (pipeline == null) throw new System.InvalidOperationException(\"URP pipeline is not initialized.\");"
assert graphics.count(old) == 1
graphics = graphics.replace(old, new, 1)
old = '''            renderer.postProcessData = AssetDatabase.LoadAssetAtPath<PostProcessData>(
                "Packages/com.unity.render-pipelines.universal/Runtime/Data/PostProcessData.asset");'''
new = '''            if (renderer == null) throw new System.InvalidOperationException("GLIKA Universal Renderer asset is missing.");
            var postData = AssetDatabase.LoadAssetAtPath<PostProcessData>(
                "Packages/com.unity.render-pipelines.universal/Runtime/Data/PostProcessData.asset");
            if (postData == null) throw new System.InvalidOperationException("URP PostProcessData asset is missing.");
            renderer.postProcessData = postData;'''
assert graphics.count(old) == 1
graphics_path.write_text(graphics.replace(old, new, 1), encoding="utf-8")

# Camera additional data is not guaranteed to exist on a scene camera.
enhancer_path = assets / "_Project/Scripts/Battle/GlikaGraphicsEnhancer.cs"
enhancer = enhancer_path.read_text(encoding="utf-8")
old = "                cam.GetUniversalAdditionalCameraData().renderPostProcessing = true;"
new = "                var additional = cam.GetComponent<UniversalAdditionalCameraData>();\n                if (additional == null) additional = cam.gameObject.AddComponent<UniversalAdditionalCameraData>();\n                additional.renderPostProcessing = true;"
assert enhancer.count(old) == 1
enhancer_path.write_text(enhancer.replace(old, new, 1), encoding="utf-8")

print("Applied final ordering, summon-stat and UI safety checks.");
