#!/usr/bin/env python3
"""Install the rarity-aware summon reveal into the disposable Unity project copy."""
from pathlib import Path

ROOT = Path("GLIKA-SUMMONERS-UNITY")
PANEL_SOURCE = Path("GLIKA-SUMMONERS-PATCHES/UI/CollectionRosterPanel.cs")
PANEL_TARGET = ROOT / "Assets/_Project/Scripts/Summoning/CollectionRosterPanel.cs"
OUT = ROOT / "Assets/_Project/Scripts/Summoning/GlikaSummonCinematicOverlay.cs"

panel = PANEL_SOURCE.read_text(encoding="utf-8")
call = "            GlikaSummonCinematicOverlay.Play(root, result);"
if call not in panel:
    # Patch each success path by method, not by a global occurrence count.
    # This remains stable if unrelated code later adds/removes selectedInstanceId resets.
    handlers = (
        ("private void SummonBasic()", "private void SummonRare()"),
        ("private void SummonWithScroll(string scrollId)", "private void UpgradeSelected()"),
    )
    for start_marker, end_marker in handlers:
        start = panel.find(start_marker)
        end = panel.find(end_marker, start + len(start_marker))
        if start < 0 or end < 0:
            raise SystemExit(f"Summon cinematic patch: handler boundary missing: {start_marker}")
        body = panel[start:end]
        needle = "            selectedInstanceId = null;"
        if body.count(needle) != 1:
            raise SystemExit(f"Summon cinematic patch: expected one success reset inside {start_marker}, found {body.count(needle)}")
        body = body.replace(needle, call + "\n" + needle, 1)
        panel = panel[:start] + body + panel[end:]
    if not PANEL_TARGET.is_file():
        raise SystemExit(f"Runtime collection panel was not installed: {PANEL_TARGET}")
    PANEL_TARGET.write_text(panel, encoding="utf-8")

OUT.parent.mkdir(parents=True, exist_ok=True)
source = r'''using System.Collections;
using UnityEngine;
using UnityEngine.UI;

namespace Glika.Summoners
{
    /// <summary>Rarity-specific, mobile-friendly portal reveal. Starts only after reward persistence succeeds.</summary>
    public sealed class GlikaSummonCinematicOverlay : MonoBehaviour
    {
        private RectTransform ringA, ringB, ringC, core;
        private RectTransform[] particles;
        private CanvasGroup group;
        private Text title, subtitle;
        private Color rarityColor;
        private float duration = 2.2f;
        private int rarityTier;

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
            rarityTier = Tier(result.Rarity);
            rarityColor = ColorForTier(rarityTier);
            duration = new[] { 1.8f, 2.0f, 2.25f, 2.65f, 3.15f }[rarityTier];

            var backdrop = gameObject.AddComponent<Image>();
            backdrop.color = new Color(.005f, .012f, .025f, .96f);
            backdrop.raycastTarget = true;

            ringA = Ring("Portal Outer", 430f, rarityTier >= 3 ? 17f : 12f, rarityColor);
            ringB = Ring("Portal Inner", 300f, rarityTier >= 2 ? 10f : 7f, Color.Lerp(rarityColor, Color.white, .58f));
            if (rarityTier >= 3)
                ringC = Ring("Portal Sigil", 205f, 5f, Color.Lerp(rarityColor, Color.white, .28f));

            core = new GameObject("Portal Core", typeof(RectTransform)).GetComponent<RectTransform>();
            core.SetParent(transform, false);
            core.anchorMin = core.anchorMax = new Vector2(.5f, .56f);
            core.sizeDelta = new Vector2(150f, 150f);
            var coreImage = core.gameObject.AddComponent<Image>();
            coreImage.color = new Color(rarityColor.r, rarityColor.g, rarityColor.b, .22f);
            coreImage.raycastTarget = false;

            int particleCount = new[] { 5, 7, 9, 12, 16 }[rarityTier];
            particles = new RectTransform[particleCount];
            for (int i = 0; i < particleCount; i++)
            {
                var dot = new GameObject("Portal Particle " + i, typeof(RectTransform));
                dot.transform.SetParent(transform, false);
                var rect = dot.GetComponent<RectTransform>();
                rect.anchorMin = rect.anchorMax = new Vector2(.5f, .56f);
                float diameter = rarityTier == 4 ? 11f : rarityTier >= 2 ? 9f : 7f;
                rect.sizeDelta = new Vector2(diameter, diameter);
                var image = dot.AddComponent<Image>();
                image.color = Color.Lerp(rarityColor, Color.white, (i % 3) * .22f);
                image.raycastTarget = false;
                particles[i] = rect;
            }

            title = MakeText("Creature Name", result.DisplayName.ToUpperInvariant(), 32, FontStyle.Bold);
            title.rectTransform.anchorMin = new Vector2(.08f, .25f);
            title.rectTransform.anchorMax = new Vector2(.92f, .35f);
            title.color = Color.white;
            subtitle = MakeText("Rarity", result.Rarity.ToUpperInvariant() + "  //  SUMMONED", 19, FontStyle.Bold);
            subtitle.rectTransform.anchorMin = new Vector2(.08f, .18f);
            subtitle.rectTransform.anchorMax = new Vector2(.92f, .25f);
            subtitle.color = rarityColor;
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
            float t = 0f;
            while (t < duration && this != null)
            {
                t += Time.unscaledDeltaTime;
                float p = Mathf.Clamp01(t / duration);
                float fadeIn = Mathf.SmoothStep(0f, 1f, Mathf.Clamp01(p / .14f));
                float fadeOut = 1f - Mathf.SmoothStep(.78f, 1f, p);
                group.alpha = fadeIn * fadeOut;

                ringA.localRotation = Quaternion.Euler(0, 0, -p * (250f + rarityTier * 55f));
                ringB.localRotation = Quaternion.Euler(0, 0, p * (390f + rarityTier * 85f));
                if (ringC != null) ringC.localRotation = Quaternion.Euler(0, 0, -p * 540f);

                float pulse = 1f + Mathf.Sin(p * Mathf.PI * (6f + rarityTier)) * (.035f + rarityTier * .008f);
                ringA.localScale = Vector3.one * (pulse * (1f + p * .10f));
                ringB.localScale = Vector3.one * (1.04f - p * .10f);
                if (ringC != null) ringC.localScale = Vector3.one * (1f + Mathf.Sin(p * Mathf.PI * 4f) * .06f);

                float coreScale = p < .48f
                    ? Mathf.Lerp(.12f, 1.2f + rarityTier * .08f, Mathf.SmoothStep(0f, 1f, p / .48f))
                    : Mathf.Lerp(1.2f + rarityTier * .08f, .86f, (p - .48f) / .52f);
                core.localScale = Vector3.one * coreScale;
                UpdateParticles(p);
                yield return null;
            }
            if (group != null) group.alpha = 0f;
            Destroy(gameObject);
        }

        private void UpdateParticles(float progress)
        {
            if (particles == null) return;
            float radius = 158f + rarityTier * 10f;
            float rotation = progress * Mathf.PI * 2f * (rarityTier % 2 == 0 ? 1f : -1f);
            for (int i = 0; i < particles.Length; i++)
            {
                float angle = rotation + Mathf.PI * 2f * i / particles.Length;
                float wobble = 1f + Mathf.Sin(progress * Mathf.PI * 8f + i) * .055f;
                particles[i].anchoredPosition = new Vector2(Mathf.Cos(angle), Mathf.Sin(angle)) * radius * wobble;
                float twinkle = .55f + .45f * Mathf.Abs(Mathf.Sin(progress * Mathf.PI * 5f + i * .7f));
                var image = particles[i].GetComponent<Image>();
                if (image != null)
                {
                    Color c = image.color;
                    c.a = twinkle;
                    image.color = c;
                }
            }
        }

        private static int Tier(string rarity)
        {
            switch ((rarity ?? "").ToLowerInvariant())
            {
                case "uncommon": return 1;
                case "rare": return 2;
                case "epic": return 3;
                case "legendary": return 4;
                default: return 0;
            }
        }

        private static Color ColorForTier(int tier)
        {
            switch (tier)
            {
                case 1: return new Color(.22f, 1f, .48f);
                case 2: return new Color(.20f, .62f, 1f);
                case 3: return new Color(.72f, .30f, 1f);
                case 4: return new Color(1f, .67f, .12f);
                default: return new Color(.72f, .82f, .92f);
            }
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
print("Installed rarity-aware summon portal overlay (visual-only; no Audio module dependency).")
