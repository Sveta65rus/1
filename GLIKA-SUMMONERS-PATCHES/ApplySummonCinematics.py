#!/usr/bin/env python3
"""Install the rarity-aware summon reveal into the disposable Unity project copy."""
from pathlib import Path

ROOT = Path("GLIKA-SUMMONERS-UNITY")
PANEL_SOURCE = Path("GLIKA-SUMMONERS-PATCHES/UI/CollectionRosterPanel.cs")
PANEL_TARGET = ROOT / "Assets/_Project/Scripts/Summoning/CollectionRosterPanel.cs"
OUT = ROOT / "Assets/_Project/Scripts/Summoning/GlikaSummonCinematicOverlay.cs"

panel = PANEL_SOURCE.read_text(encoding="utf-8")
call = "            SummonCinematicOverlay.Play(root, result);"
if call not in panel:
    needle = "            selectedInstanceId = null;"
    if panel.count(needle) != 2:
        raise SystemExit("Expected exactly two successful summon result handlers; refusing ambiguous UI patch.")
    panel = panel.replace(needle, call + "\n" + needle)
    if not PANEL_TARGET.is_file():
        raise SystemExit(f"Runtime collection panel was not installed: {PANEL_TARGET}")
    PANEL_TARGET.write_text(panel, encoding="utf-8")

OUT.parent.mkdir(parents=True, exist_ok=True)
source = r'''using System.Collections;
using UnityEngine;
using UnityEngine.UI;

namespace Glika.Summoners
{
    /// <summary>Mobile-friendly, rarity-aware portal reveal. Runs only after reward persistence succeeds.</summary>
    public sealed class GlikaSummonCinematicOverlay : MonoBehaviour
    {
        private RectTransform ringA, ringB, core;
        private CanvasGroup group;
        private Text title, subtitle;
        private AudioSource audioSource;
        private Color rarityColor;
        private float duration = 2.35f;

        public static void Play(Transform parent, SummonResult result)
        {
            if (parent == null || result == null) return;
            var go = new GameObject("GLIKA Summon Portal Reveal", typeof(RectTransform), typeof(CanvasGroup));
            go.transform.SetParent(parent, false);
            var rect = go.GetComponent<RectTransform>();
            rect.anchorMin = Vector2.zero; rect.anchorMax = Vector2.one;
            rect.offsetMin = Vector2.zero; rect.offsetMax = Vector2.zero;
            var view = go.AddComponent<GlikaSummonCinematicOverlay>();
            view.Build(result);
            view.StartCoroutine(view.Run());
        }

        private void Build(SummonResult result)
        {
            group = GetComponent<CanvasGroup>();
            group.alpha = 0f;
            rarityColor = ColorFor(result.Rarity);
            var backdrop = gameObject.AddComponent<Image>();
            backdrop.color = new Color(.005f, .012f, .025f, .94f);
            backdrop.raycastTarget = true;

            ringA = Ring("Portal Outer", 430f, 13f, rarityColor);
            ringB = Ring("Portal Inner", 310f, 8f, Color.Lerp(rarityColor, Color.white, .55f));
            core = new GameObject("Portal Core", typeof(RectTransform)).GetComponent<RectTransform>();
            core.SetParent(transform, false);
            core.anchorMin = core.anchorMax = new Vector2(.5f, .56f);
            core.sizeDelta = new Vector2(150f, 150f);
            var coreImage = core.gameObject.AddComponent<Image>();
            coreImage.color = new Color(rarityColor.r, rarityColor.g, rarityColor.b, .22f);
            coreImage.raycastTarget = false;

            title = MakeText("Creature Name", result.DisplayName.ToUpperInvariant(), 32, FontStyle.Bold);
            title.rectTransform.anchorMin = new Vector2(.08f, .25f);
            title.rectTransform.anchorMax = new Vector2(.92f, .35f);
            title.color = Color.white;
            subtitle = MakeText("Rarity", result.Rarity.ToUpperInvariant() + "  //  SUMMONED", 19, FontStyle.Bold);
            subtitle.rectTransform.anchorMin = new Vector2(.08f, .18f);
            subtitle.rectTransform.anchorMax = new Vector2(.92f, .25f);
            subtitle.color = rarityColor;

            audioSource = gameObject.AddComponent<AudioSource>();
            audioSource.playOnAwake = false;
            audioSource.spatialBlend = 0f;
            audioSource.volume = .22f;
            audioSource.clip = CreatePortalTone(rarityColor);
        }

        private RectTransform Ring(string name, float diameter, float thickness, Color color)
        {
            var go = new GameObject(name, typeof(RectTransform));
            go.transform.SetParent(transform, false);
            var rect = go.GetComponent<RectTransform>();
            rect.anchorMin = rect.anchorMax = new Vector2(.5f, .56f);
            rect.sizeDelta = new Vector2(diameter, diameter);
            var graphic = go.AddComponent<GlikaPortalRingGraphic>();
            graphic.RingThickness = thickness;
            graphic.color = color;
            return rect;
        }

        private Text MakeText(string name, string value, int size, FontStyle style)
        {
            var go = new GameObject(name, typeof(RectTransform));
            go.transform.SetParent(transform, false);
            var text = go.AddComponent<Text>();
            text.font = Resources.GetBuiltinResource<Font>("Arial.ttf");
            text.text = value;
            text.fontSize = size;
            text.fontStyle = style;
            text.alignment = TextAnchor.MiddleCenter;
            text.raycastTarget = false;
            return text;
        }

        private IEnumerator Run()
        {
            if (audioSource != null && audioSource.clip != null) audioSource.Play();
            float t = 0f;
            while (t < duration)
            {
                t += Time.unscaledDeltaTime;
                float p = Mathf.Clamp01(t / duration);
                group.alpha = p < .16f ? p / .16f : (p > .82f ? (1f - p) / .18f : 1f);
                ringA.localRotation = Quaternion.Euler(0, 0, -p * 270f);
                ringB.localRotation = Quaternion.Euler(0, 0, p * 420f);
                float pulse = 1f + Mathf.Sin(p * Mathf.PI * 8f) * .045f + p * .16f;
                ringA.localScale = Vector3.one * pulse;
                ringB.localScale = Vector3.one * (1.05f - p * .12f);
                core.localScale = Vector3.one * (p < .48f ? Mathf.Lerp(.25f, 1.15f, p / .48f) : Mathf.Lerp(1.15f, .85f, (p - .48f) / .52f));
                yield return null;
            }
            Destroy(gameObject);
        }

        private static Color ColorFor(string rarity)
        {
            switch ((rarity ?? "").ToLowerInvariant())
            {
                case "uncommon": return new Color(.22f, 1f, .48f);
                case "rare": return new Color(.20f, .62f, 1f);
                case "epic": return new Color(.72f, .30f, 1f);
                case "legendary": return new Color(1f, .67f, .12f);
                default: return new Color(.72f, .82f, .92f);
            }
        }

        private static AudioClip CreatePortalTone(Color tint)
        {
            const int rate = 22050;
            const float seconds = 1.15f;
            int count = Mathf.CeilToInt(rate * seconds);
            var samples = new float[count];
            float pitch = 250f + tint.r * 170f + tint.g * 90f;
            for (int i = 0; i < count; i++)
            {
                float x = i / (float)rate;
                float envelope = Mathf.Sin(Mathf.PI * Mathf.Clamp01(x / seconds));
                float sweep = pitch + 620f * x;
                samples[i] = (Mathf.Sin(2f * Mathf.PI * sweep * x) * .55f +
                    Mathf.Sin(2f * Mathf.PI * sweep * .5f * x) * .22f) * envelope * .18f;
            }
            var clip = AudioClip.Create("GLIKA_Portal_Synth", count, 1, rate, false);
            clip.SetData(samples, 0);
            return clip;
        }
    }

    /// <summary>Procedural segmented ring; no external sprite or shader dependency.</summary>
    public sealed class GlikaPortalRingGraphic : MaskableGraphic
    {
        public float RingThickness = 10f;
        protected override void OnPopulateMesh(VertexHelper vh)
        {
            vh.Clear();
            const int segments = 96;
            float radius = Mathf.Min(rectTransform.rect.width, rectTransform.rect.height) * .5f;
            float inner = Mathf.Max(0f, radius - RingThickness);
            for (int i = 0; i < segments; i++)
            {
                float a0 = Mathf.PI * 2f * i / segments;
                float a1 = Mathf.PI * 2f * (i + 1) / segments;
                int start = vh.currentVertCount;
                vh.AddVert(new Vector3(Mathf.Cos(a0) * radius, Mathf.Sin(a0) * radius), color, Vector2.zero);
                vh.AddVert(new Vector3(Mathf.Cos(a1) * radius, Mathf.Sin(a1) * radius), color, Vector2.zero);
                vh.AddVert(new Vector3(Mathf.Cos(a1) * inner, Mathf.Sin(a1) * inner), color, Vector2.zero);
                vh.AddVert(new Vector3(Mathf.Cos(a0) * inner, Mathf.Sin(a0) * inner), color, Vector2.zero);
                vh.AddTriangle(start, start + 1, start + 2);
                vh.AddTriangle(start, start + 2, start + 3);
            }
        }
    }
}
'''
OUT.write_text(source, encoding="utf-8")
print("Installed rarity-aware summon portal overlay and synthesized portal audio.")
