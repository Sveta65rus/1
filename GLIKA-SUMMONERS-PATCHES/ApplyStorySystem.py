#!/usr/bin/env python3
"""Install the data-driven Chapter 1 story presenter into the disposable Unity copy."""
from __future__ import annotations
import json
import shutil
from pathlib import Path

PATCH = Path(__file__).resolve().parent
PROJECT = PATCH.parent / "GLIKA-SUMMONERS-UNITY"
BATTLE = PROJECT / "Assets/_Project/Scripts/Battle/BattlePrototype.cs"
RUNTIME = PROJECT / "Assets/_Project/Scripts/Campaign/GlikaStoryPresenter.cs"
DATA = PATCH / "Data/StoryChapter01.v1.json"
RESOURCE = PROJECT / "Assets/Resources/GLIKA_StoryChapter01.json"

def replace_method(source: str, start: str, end: str, replacement: str, label: str) -> str:
    if source.count(start) != 1:
        raise SystemExit("ApplyStorySystem: expected exactly one start anchor for " + label)
    begin = source.find(start)
    finish = source.find(end, begin + len(start))
    if finish < 0:
        raise SystemExit("ApplyStorySystem: end anchor missing for " + label)
    return source[:begin] + replacement.rstrip() + "\n\n" + source[finish:]

if not PROJECT.is_dir() or not BATTLE.is_file():
    raise SystemExit("ApplyStorySystem: disposable Unity BattlePrototype is missing")
catalog = json.loads(DATA.read_text(encoding="utf-8"))
if catalog.get("schemaVersion") != 1 or len(catalog.get("scenes", [])) != 6:
    raise SystemExit("ApplyStorySystem: expected schema v1 with six Chapter 1 scenes")
event_ids = [x.get("eventId") for x in catalog["scenes"]]
if len(set(event_ids)) != 6 or any(not x for x in event_ids):
    raise SystemExit("ApplyStorySystem: story event IDs must be unique and non-empty")
RESOURCE.parent.mkdir(parents=True, exist_ok=True)
shutil.copyfile(DATA, RESOURCE)
RUNTIME.parent.mkdir(parents=True, exist_ok=True)

runtime = r'''using System;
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
        private Text titleText, signalText, speakerText, bodyText, nextLabel;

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
            var card = new GameObject("Story Card", typeof(RectTransform), typeof(Image), typeof(Outline));
            card.transform.SetParent(transform, false);
            var rect = card.GetComponent<RectTransform>();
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
            CreateButton(card.transform, "ПРОДОЛЖИТЬ", new Vector2(.68f, .12f), new Vector2(300f, 64f), Advance, out nextLabel);
            CreateButton(card.transform, "ПРОПУСТИТЬ", new Vector2(.32f, .12f), new Vector2(260f, 64f), Finish, out _);
            ShowLine();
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

        private static void CreateButton(Transform parent, string caption, Vector2 anchor, Vector2 size, Action action, out Text label)
        {
            var go = new GameObject(caption, typeof(RectTransform), typeof(Image), typeof(Button)); go.transform.SetParent(parent, false);
            var rect = go.GetComponent<RectTransform>();
            rect.anchorMin = rect.anchorMax = anchor; rect.pivot = new Vector2(.5f, .5f);
            rect.anchoredPosition = Vector2.zero; rect.sizeDelta = size;
            var image = go.GetComponent<Image>(); image.color = new Color(.025f, .19f, .11f, 1f);
            var button = go.GetComponent<Button>(); button.targetGraphic = image; button.onClick.AddListener(() => action());
            label = CreateText(go.transform, "Label", caption, new Vector2(.5f, .5f), size, 22, new Color(.55f, 1f, .72f), TextAnchor.MiddleCenter);
            label.rectTransform.offsetMin = Vector2.zero; label.rectTransform.offsetMax = Vector2.zero;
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
'''
RUNTIME.write_text(runtime, encoding="utf-8")

begin_method = """        private void BeginSelectedStage()
        {
            if (battleStarted || !CampaignProgress.IsStageUnlocked(selectedStageNumber)) return;
            currentStage = CampaignCatalog.GetStage(selectedStageNumber);
            if (currentStage == null) return;
            CancelInvoke(nameof(EnemyTurn));
            enemyTurnPending = false;
            battleStarted = true;
            shopOpen = false;
            if (shopButton != null) shopButton.gameObject.SetActive(false);
            if (collectionButton != null) collectionButton.gameObject.SetActive(false);
            if (collectionText != null) collectionText.gameObject.SetActive(false);
            if (collectionCloseButton != null) collectionCloseButton.gameObject.SetActive(false);
            foreach (var button in shopItemButtons) button.gameObject.SetActive(false);
            if (guardianButton != null) guardianButton.gameObject.SetActive(false);
            if (shopCloseButton != null) shopCloseButton.gameObject.SetActive(false);
            if (previousStageButton != null) previousStageButton.gameObject.SetActive(false);
            if (nextStageButton != null) nextStageButton.gameObject.SetActive(false);
            if (startStageButton != null) startStageButton.gameObject.SetActive(false);
            if (GlikaStoryPresenter.TryShow(safeAreaRoot, currentStage.StageNumber, "BeforeFirstBattle", BeginStageCombat))
                return;
            BeginStageCombat();
        }

        private void BeginStageCombat()
        {
            BuildCombatants();
            if (pauseButton != null) pauseButton.gameObject.SetActive(true);
            WriteLog("TAP AN ENEMY TO SELECT A TARGET. ATTACK, USE YOUR SIGNATURE SKILL OR DEFEND.");
            WriteLog("ENTERING " + currentStage.Title.ToUpperInvariant() + ".");
            StartRound();
            RefreshHud();
        }"""
restart_method = """        private void RestartStage()
        {
            CancelInvoke(nameof(EnemyTurn));
            enemyTurnPending = false;
            lastPlayerActionTime = -1f;
            bool wasDefeat = battleOver && enemies.Any(x => x.Alive);
            int nextStageNumber = CampaignProgress.HighestUnlockedStage;
            if (battleOver && currentStage != null)
                nextStageNumber = wasDefeat ? currentStage.StageNumber :
                    Mathf.Min(currentStage.StageNumber + 1, CampaignProgress.HighestUnlockedStage);
            foreach (var visual in visuals.Values)
                if (visual != null) Destroy(visual);
            allies.Clear(); enemies.Clear(); turnQueue.Clear(); visuals.Clear(); healthBars.Clear(); targetMarkers.Clear();
            ClearTargetSelection();
            selectedStageNumber = Mathf.Clamp(nextStageNumber, 1, CampaignCatalog.StageCount);
            currentStage = CampaignCatalog.GetStage(selectedStageNumber);
            if (currentStage == null) return;
            round = 0; battleOver = false; battleStarted = true; active = null;
            if (pauseButton != null) pauseButton.gameObject.SetActive(false);
            if (continueButton != null) continueButton.gameObject.SetActive(false);
            if (GlikaStoryPresenter.TryShow(safeAreaRoot, currentStage.StageNumber, "BeforeFirstBattle", BeginRestartedStage))
                return;
            BeginRestartedStage();
        }

        private void BeginRestartedStage()
        {
            BuildCombatants();
            if (pauseButton != null) pauseButton.gameObject.SetActive(true);
            if (continueButton != null) continueButton.gameObject.SetActive(false);
            WriteLog("ENTERING " + (currentStage == null ? "CAMPAIGN" : currentStage.Title.ToUpperInvariant()) + ".");
            StartRound();
            RefreshHud();
        }"""

battle = BATTLE.read_text(encoding="utf-8")
battle = replace_method(battle, "        private void BeginSelectedStage()", "        private void RestartStage()", begin_method, "begin stage")
battle = replace_method(battle, "        private void RestartStage()", "        private void EndTurn()", restart_method, "restart stage")

victory_anchors = (
    'turnText.text=GlikaRussianLocalization.Translate("BATTLE COMPLETE");',
    'turnText.text="BATTLE COMPLETE";'
)
matches = [anchor for anchor in victory_anchors if battle.count(anchor) == 1]
if len(matches) != 1:
    candidates = [line.strip() for line in battle.splitlines() if "BATTLE COMPLETE" in line or "БОЙ ЗАВЕРШЁН" in line]
    raise SystemExit("ApplyStorySystem: expected one battle-complete anchor; found " + repr(candidates))
victory_anchor = matches[0]
victory_hook = """if (!defeated && currentStage != null)
                {
                    string storyTrigger = currentStage.StageNumber == 5 ? "ChapterComplete" : "AfterVictory";
                    if (GlikaStoryPresenter.TryShow(safeAreaRoot, currentStage.StageNumber, storyTrigger,
                        () => { if (continueButton != null) continueButton.gameObject.SetActive(true); }))
                    {
                        if (continueButton != null) continueButton.gameObject.SetActive(false);
                    }
                }
                """
battle = battle.replace(victory_anchor, victory_hook + victory_anchor, 1)
if "GlikaStoryPresenter.TryShow" not in battle or "ChapterComplete" not in battle:
    raise SystemExit("ApplyStorySystem: story triggers were not installed")
BATTLE.write_text(battle, encoding="utf-8")
print("Installed six-scene Chapter 1 story presenter and campaign hooks.")
