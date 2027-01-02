using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UI;

namespace Glika.Summoners
{
    /// <summary>Shared look of buttons, panels and texts. Positions are given in a 1920 x 886 layout.</summary>
    public static class GlikaUi
    {
        public const float Width = 1920f, Height = 886f;
        public static readonly Color Green = new Color32(0, 255, 102, 255);
        public static readonly Color Mint = new Color32(210, 214, 220, 255);
        public static readonly Color Gold = new Color32(255, 200, 70, 255);
        public static readonly Color GoldText = new Color32(255, 220, 130, 255);
        public static readonly Color Red = new Color32(255, 110, 90, 255);
        public static readonly Color Blue = new Color32(80, 170, 255, 255);
        public static readonly Color Violet = new Color32(190, 120, 255, 255);
        public static readonly Color Grey = new Color32(150, 158, 166, 255);
        public static readonly Color Dark = new Color32(12, 14, 16, 238);
        public static readonly Color Bright = new Color32(36, 40, 46, 248);
        public static readonly Color Glass = new Color32(8, 10, 12, 200);
        public static readonly Color Line = new Color32(0, 255, 102, 255);

        private static readonly Dictionary<string, Sprite> sprites = new Dictionary<string, Sprite>();

        public static Sprite Box(Color fill, Color line, int border)
        {
            string key = ColorUtility.ToHtmlStringRGBA(fill) + ColorUtility.ToHtmlStringRGBA(line) + border;
            if (sprites.TryGetValue(key, out var cached) && cached != null) return cached;
            const int size = 64, radius = 18;
            var texture = new Texture2D(size, size, TextureFormat.RGBA32, false) { wrapMode = TextureWrapMode.Clamp };
            for (int y = 0; y < size; y++)
                for (int x = 0; x < size; x++)
                {
                    float px = x + .5f, py = y + .5f;
                    float dx = Mathf.Max(radius - px, px - (size - radius), 0f);
                    float dy = Mathf.Max(radius - py, py - (size - radius), 0f);
                    float inside = dx > 0f && dy > 0f ? radius - Mathf.Sqrt(dx * dx + dy * dy)
                        : Mathf.Min(Mathf.Min(px, size - px), Mathf.Min(py, size - py));
                    var color = Color.Lerp(line, fill, Mathf.Clamp01(inside - border + .5f));
                    color.a *= Mathf.Clamp01(inside + .5f);
                    texture.SetPixel(x, y, color);
                }
            texture.Apply();
            var sprite = Sprite.Create(texture, new Rect(0, 0, size, size), new Vector2(.5f, .5f), 100f, 0,
                SpriteMeshType.FullRect, new Vector4(24, 24, 24, 24));
            sprites[key] = sprite;
            return sprite;
        }

        public static void Place(RectTransform rect, float x, float y, float width, float height)
        {
            rect.anchorMin = rect.anchorMax = new Vector2(x / Width, 1f - y / Height);
            rect.pivot = new Vector2(.5f, .5f);
            rect.anchoredPosition = Vector2.zero;
            rect.sizeDelta = new Vector2(width, height);
        }

        public static RectTransform New(Transform parent, string name)
        {
            var go = new GameObject(name, typeof(RectTransform));
            go.transform.SetParent(parent, false);
            return (RectTransform)go.transform;
        }

        public static Image Panel(Transform parent, float x, float y, float width, float height, Color fill, Color line, int border = 3)
        {
            var rect = New(parent, "Panel");
            var image = rect.gameObject.AddComponent<Image>();
            image.sprite = Box(fill, line, border);
            image.type = Image.Type.Sliced;
            image.raycastTarget = false;
            Place(rect, x, y, width, height);
            return image;
        }

        public static void Write(Text text, int size, Color color, TextAnchor anchor)
        {
            text.font = Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");
            text.fontSize = size;
            text.fontStyle = FontStyle.Bold;
            text.color = color;
            text.alignment = anchor;
            text.supportRichText = true;
            text.horizontalOverflow = HorizontalWrapMode.Wrap;
            text.verticalOverflow = VerticalWrapMode.Overflow;
            text.raycastTarget = false;
            var edge = text.GetComponent<Outline>();
            if (edge == null) edge = text.gameObject.AddComponent<Outline>();
            edge.effectColor = new Color(0f, 0f, 0f, .95f);
            edge.effectDistance = new Vector2(2.4f, -2.4f);
        }

        public static Text Label(Transform parent, string value, float x, float y, float width, float height,
            int size, Color color, TextAnchor anchor = TextAnchor.MiddleCenter)
        {
            var rect = New(parent, "Label");
            var text = rect.gameObject.AddComponent<Text>();
            Write(text, size, color, anchor);
            text.text = value;
            Place(rect, x, y, width, height);
            return text;
        }

        public static void Style(Button button, Color line, Color fill, int size)
        {
            var image = (Image)button.targetGraphic;
            image.sprite = Box(fill, line, 4);
            image.type = Image.Type.Sliced;
            image.color = Color.white;
            var text = button.GetComponentInChildren<Text>(true);
            if (text != null) Write(text, size, Color.white, TextAnchor.MiddleCenter);
        }

        public static Button Button(Transform parent, string caption, float x, float y, float width, float height,
            int size, Color line, Color fill, UnityEngine.Events.UnityAction action)
        {
            var rect = New(parent, caption);
            var image = rect.gameObject.AddComponent<Image>();
            var button = rect.gameObject.AddComponent<Button>();
            button.targetGraphic = image;
            if (action != null) button.onClick.AddListener(action);
            var label = New(rect, "Label");
            label.anchorMin = Vector2.zero; label.anchorMax = Vector2.one;
            label.offsetMin = Vector2.zero; label.offsetMax = Vector2.zero;
            label.gameObject.AddComponent<Text>().text = caption;
            Style(button, line, fill, size);
            Place(rect, x, y, width, height);
            return button;
        }

        public static Image Fill(Transform parent, Color color, bool blockClicks)
        {
            var rect = New(parent, "Fill");
            rect.anchorMin = Vector2.zero;
            rect.anchorMax = Vector2.one;
            rect.offsetMin = Vector2.zero;
            rect.offsetMax = Vector2.zero;
            var image = rect.gameObject.AddComponent<Image>();
            image.color = color;
            image.raycastTarget = blockClicks;
            return image;
        }

        public static void Icon(Button button, string resource)
        {
            if (button == null) return;
            var texture = Resources.Load<Texture2D>(resource);
            if (texture == null) return;
            var existing = button.transform.Find("Icon");
            RawImage image;
            if (existing == null)
            {
                var rect = New(button.transform, "Icon");
                image = rect.gameObject.AddComponent<RawImage>();
                image.raycastTarget = false;
            }
            else image = existing.GetComponent<RawImage>();
            image.texture = texture;
            image.enabled = true;
            var spot = image.rectTransform;
            spot.anchorMin = new Vector2(.16f, .30f);
            spot.anchorMax = new Vector2(.84f, .92f);
            spot.offsetMin = Vector2.zero;
            spot.offsetMax = Vector2.zero;
            var label = button.GetComponentInChildren<Text>(true);
            if (label != null)
            {
                label.rectTransform.anchorMin = new Vector2(.04f, .02f);
                label.rectTransform.anchorMax = new Vector2(.96f, .32f);
                label.rectTransform.offsetMin = Vector2.zero;
                label.rectTransform.offsetMax = Vector2.zero;
                label.fontSize = Mathf.Min(label.fontSize, 16);
            }
        }

        public static RawImage Picture(Transform parent, string resource, float x, float y, float width, float height)
        {
            var rect = New(parent, "Picture");
            var image = rect.gameObject.AddComponent<RawImage>();
            image.raycastTarget = false;
            image.texture = string.IsNullOrEmpty(resource) ? null : Resources.Load<Texture2D>(resource);
            image.enabled = image.texture != null;
            Place(rect, x, y, width, height);
            return image;
        }
    }
}
