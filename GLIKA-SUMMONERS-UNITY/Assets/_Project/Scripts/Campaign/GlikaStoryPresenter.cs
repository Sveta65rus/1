using System;
using UnityEngine;
using UnityEngine.UI;

namespace Glika.Summoners
{
    [Serializable] internal sealed class GlikaStoryCatalog { public int schemaVersion; public GlikaStoryScene[] scenes; }
    [Serializable] internal sealed class GlikaStoryScene { public string eventId; public int stageNumber; public string trigger; public string sceneTitleRu; public bool oncePerStage; public GlikaStoryLine[] lines; }
    [Serializable] internal sealed class GlikaStoryLine { public string speakerNameRu; public string textRu; public bool glikaSignal; }

    public sealed class GlikaStoryPresenter : MonoBehaviour
    {
        private static GlikaStoryPresenter activeInstance;
        private GlikaStoryScene scene;
        private Action completed;
        private int lineIndex;
        private Text titleText, signalText, speakerText, bodyText, nextLabel, skipLabel;
        private RectTransform cardRect, layoutParent, nextButtonRect, skipButtonRect;
        private Vector2 lastLayoutSize;

        public static bool TryShow(Transform parent, int stageNumber, string trigger, Action onComplete)
        {
            if (parent == null || activeInstance != null) return false;
            TextAsset asset = Resources.Load<TextAsset>("GLIKA_StoryChapter01");
            if (asset == null) return false;
            GlikaStoryCatalog catalog = JsonUtility.FromJson<GlikaStoryCatalog>(asset.text);
            if (catalog == null || catalog.schemaVersion != 1 || catalog.scenes == null) return false;
            GlikaStoryScene selected = null;
            foreach (GlikaStoryScene candidate in catalog.scenes)
                if (candidate != null && candidate.stageNumber == stageNumber &&
                    string.Equals(candidate.trigger, trigger, StringComparison.Ordinal)) { selected = candidate; break; }
            if (selected == null || string.IsNullOrWhiteSpace(selected.eventId) || selected.lines == null || selected.lines.Length == 0) return false;
            string key = "GLIKA_STORY_SEEN_" + selected.eventId;
            if (selected.oncePerStage && PlayerPrefs.GetInt(key, 0) == 1) return false;

            var root = new GameObject("GLIKA Story Overlay", typeof(RectTransform), typeof(Image));
            root.transform.SetParent(parent, false);
            var rootRect = root.GetComponent<RectTransform>();
            rootRect.anchorMin = Vector2.zero; rootRect.anchorMax = Vector2.one;
            rootRect.offsetMin = Vector2.zero; rootRect.offsetMax = Vector2.zero;
            var dim = root.GetComponent<Image>();
            dim.color = new Color(.002f, .012f, .009f, .88f); dim.raycastTarget = true;
            activeInstance = root.AddComponent<GlikaStoryPresenter>();
            activeInstance.Initialize(selected, onComplete);
            return true;
        }

        private void Initialize(GlikaStoryScene data, Action onComplete)
        {
            scene = data; completed = onComplete;
            layoutParent = transform.parent as RectTransform;
            var card = new GameObject("Story Card", typeof(RectTransform), typeof(Image), typeof(Outline));
            card.transform.SetParent(transform, false);
            var rect = card.GetComponent<RectTransform>();
            cardRect = rect;
            rect.anchorMin = rect.anchorMax = new Vector2(.5f, .5f);
            rect.pivot = new Vector2(.5f, .5f); rect.anchoredPosition = Vector2.zero;
            rect.sizeDelta = new Vector2(1180f, 560f);
            card.GetComponent<Image>().color = new Color(.008f, .045f, .032f, .99f);
            var outline = card.GetComponent<Outline>();
            outline.effectColor = new Color(.12f, 1f, .48f, .9f);
            outline.effectDistance = new Vector2(3f, 3f);
            titleText = CreateText(card.transform, "Chapter Title", scene.sceneTitleRu, new Vector2(.5f, .91f), new Vector2(1000f, 64f), 32, new Color(.35f, 1f, .62f), TextAnchor.MiddleCenter);
            signalText = CreateText(card.transform, "GLIKA Signal", "", new Vector2(.5f, .77f), new Vector2(1000f, 44f), 20, new Color(.35f, 1f, .62f), TextAnchor.MiddleCenter);
            speakerText = CreateText(card.transform, "Speaker", "", new Vector2(.5f, .65f), new Vector2(1000f, 54f), 26, Color.white, TextAnchor.MiddleCenter);
            bodyText = CreateText(card.transform, "Dialogue", "", new Vector2(.5f, .42f), new Vector2(1000f, 190f), 27, new Color(.82f, 1f, .88f), TextAnchor.MiddleCenter);
            bodyText.horizontalOverflow = HorizontalWrapMode.Wrap;
            bodyText.verticalOverflow = VerticalWrapMode.Overflow;
            bodyText.supportRichText = false;
            CreateButton(card.transform, "ПРОДОЛЖИТЬ", new Vector2(.68f, .12f), new Vector2(300f, 64f), Advance, out nextLabel, out nextButtonRect);
            CreateButton(card.transform, "ПРОПУСТИТЬ", new Vector2(.32f, .12f), new Vector2(260f, 64f), Finish, out skipLabel, out skipButtonRect);
            ShowLine();
            ApplyResponsiveLayout();
        }

        private static Text CreateText(Transform parent, string objectName, string value, Vector2 anchor, Vector2 size, int fontSize, Color color, TextAnchor alignment)
        {
            var go = new GameObject(objectName, typeof(RectTransform)); go.transform.SetParent(parent, false);
            var rect = go.GetComponent<RectTransform>();
            rect.anchorMin = rect.anchorMax = anchor; rect.pivot = new Vector2(.5f, .5f);
            rect.anchoredPosition = Vector2.zero; rect.sizeDelta = size;
            var text = go.AddComponent<Text>();
            text.font = Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");
            text.text = value; text.fontSize = fontSize; text.alignment = alignment; text.color = color;
            return text;
        }

        private static void CreateButton(Transform parent, string caption, Vector2 anchor, Vector2 size, Action action, out Text label, out RectTransform buttonRect)
        {
            var go = new GameObject(caption, typeof(RectTransform), typeof(Image), typeof(Button)); go.transform.SetParent(parent, false);
            var rect = go.GetComponent<RectTransform>();
            rect.anchorMin = rect.anchorMax = anchor; rect.pivot = new Vector2(.5f, .5f);
            rect.anchoredPosition = Vector2.zero; rect.sizeDelta = size;
            buttonRect = rect;
            var image = go.GetComponent<Image>(); image.color = new Color(.025f, .19f, .11f, 1f);
            var button = go.GetComponent<Button>(); button.targetGraphic = image; button.onClick.AddListener(() => action());
            label = CreateText(go.transform, "Label", caption, new Vector2(.5f, .5f), size, 22, new Color(.55f, 1f, .72f), TextAnchor.MiddleCenter);
            label.rectTransform.offsetMin = Vector2.zero; label.rectTransform.offsetMax = Vector2.zero;
        }

        private void Update()
        {
            if (layoutParent == null || cardRect == null) return;
            Vector2 currentSize = layoutParent.rect.size;
            if ((currentSize - lastLayoutSize).sqrMagnitude > 1f)
                ApplyResponsiveLayout();
        }

        private static void SetRect(RectTransform rect, Vector2 anchor, Vector2 size)
        {
            if (rect == null) return;
            rect.anchorMin = rect.anchorMax = anchor;
            rect.pivot = new Vector2(.5f, .5f);
            rect.anchoredPosition = Vector2.zero;
            rect.sizeDelta = size;
        }

        private static void SetTextLayout(Text text, Vector2 anchor, Vector2 size, int fontSize)
        {
            if (text == null) return;
            SetRect(text.rectTransform, anchor, size);
            text.fontSize = fontSize;
            text.resizeTextForBestFit = true;
            text.resizeTextMinSize = Mathf.Max(12, fontSize - 5);
            text.resizeTextMaxSize = fontSize;
        }

        private void ApplyResponsiveLayout()
        {
            if (layoutParent == null || cardRect == null) return;
            Vector2 available = layoutParent.rect.size;
            if (available.x <= 0f || available.y <= 0f) return;

            float width = Mathf.Min(1180f, available.x - 40f);
            float height = Mathf.Min(560f, available.y - 40f);
            if (width <= 0f || height <= 0f) return;

            lastLayoutSize = available;
            cardRect.sizeDelta = new Vector2(width, height);

            float inset = Mathf.Clamp(width * .055f, 12f, 64f);
            float contentWidth = Mathf.Max(80f, width - inset * 2f);
            float scale = Mathf.Clamp(Mathf.Min(width / 1180f, height / 560f), .55f, 1f);
            int titleFont = Mathf.Clamp(Mathf.RoundToInt(32f * scale), 16, 32);
            int signalFont = Mathf.Clamp(Mathf.RoundToInt(20f * scale), 13, 20);
            int speakerFont = Mathf.Clamp(Mathf.RoundToInt(26f * scale), 14, 26);
            int bodyFont = Mathf.Clamp(Mathf.RoundToInt(27f * scale), 14, 27);
            int buttonFont = Mathf.Clamp(Mathf.RoundToInt(22f * scale), 12, 22);

            SetTextLayout(titleText, new Vector2(.5f, .91f), new Vector2(contentWidth, height * .12f), titleFont);
            SetTextLayout(signalText, new Vector2(.5f, .77f), new Vector2(contentWidth, height * .08f), signalFont);
            SetTextLayout(speakerText, new Vector2(.5f, .65f), new Vector2(contentWidth, height * .10f), speakerFont);
            SetTextLayout(bodyText, new Vector2(.5f, .42f), new Vector2(contentWidth, height * .34f), bodyFont);
            bodyText.horizontalOverflow = HorizontalWrapMode.Wrap;
            bodyText.verticalOverflow = VerticalWrapMode.Truncate;
            bodyText.resizeTextForBestFit = true;
            bodyText.resizeTextMinSize = Mathf.Max(12, bodyFont - 6);
            bodyText.resizeTextMaxSize = bodyFont;

            float buttonGap = Mathf.Clamp(width * .035f, 8f, 28f);
            float buttonWidth = Mathf.Max(64f, (contentWidth - buttonGap) * .5f);
            float buttonHeight = Mathf.Clamp(height * .12f, 38f, 68f);
            float centerOffset = (buttonWidth + buttonGap) * .5f;
            SetRect(skipButtonRect, new Vector2(.5f - centerOffset / width, .12f), new Vector2(buttonWidth, buttonHeight));
            SetRect(nextButtonRect, new Vector2(.5f + centerOffset / width, .12f), new Vector2(buttonWidth, buttonHeight));
            SetTextLayout(skipLabel, new Vector2(.5f, .5f), new Vector2(Mathf.Max(48f, buttonWidth - 12f), buttonHeight - 8f), buttonFont);
            SetTextLayout(nextLabel, new Vector2(.5f, .5f), new Vector2(Mathf.Max(48f, buttonWidth - 12f), buttonHeight - 8f), buttonFont);
        }

        private void ShowLine()
        {
            GlikaStoryLine line = scene.lines[lineIndex];
            titleText.text = scene.sceneTitleRu;
            signalText.text = line.glikaSignal ? "GLIKA // СИГНАЛ" : "АРХИВ // ПАМЯТЬ";
            speakerText.text = line.speakerNameRu; bodyText.text = line.textRu;
            nextLabel.text = lineIndex == scene.lines.Length - 1 ? "ЗАКРЫТЬ" : "ПРОДОЛЖИТЬ";
        }

        private void Advance()
        {
            lineIndex++;
            if (lineIndex >= scene.lines.Length) { Finish(); return; }
            ShowLine();
        }

        private void Finish()
        {
            if (scene != null && scene.oncePerStage && !string.IsNullOrWhiteSpace(scene.eventId))
            { PlayerPrefs.SetInt("GLIKA_STORY_SEEN_" + scene.eventId, 1); PlayerPrefs.Save(); }
            Action callback = completed; completed = null;
            if (activeInstance == this) activeInstance = null;
            if (callback != null) callback();
            Destroy(gameObject);
        }

        private void OnDestroy() { if (activeInstance == this) activeInstance = null; }
    }
}
