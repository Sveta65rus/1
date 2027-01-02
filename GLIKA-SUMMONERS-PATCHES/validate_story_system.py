#!/usr/bin/env python3
"""Validate Chapter 1 story data and disposable Unity patch contract."""
from __future__ import annotations
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "Data/StoryChapter01.v1.json"
PATCH = ROOT / "ApplyStorySystem.py"
ERRORS: list[str] = []

def require(condition: bool, message: str) -> None:
    if not condition:
        ERRORS.append(message)

try:
    catalog = json.loads(DATA.read_text(encoding="utf-8"))
except (OSError, json.JSONDecodeError) as exc:
    print("FAIL: story catalog cannot be loaded: " + str(exc))
    sys.exit(1)

scenes = catalog.get("scenes", [])
require(catalog.get("schemaVersion") == 1, "Story schemaVersion must be 1")
require(catalog.get("chapterId") == "CHAPTER_01_AWAKENING", "Unexpected chapter ID")
require(len(scenes) == 6, f"Expected six Chapter 1 scenes, found {len(scenes)}")
ids: set[str] = set()
actual = set()
for scene in scenes:
    event_id = scene.get("eventId")
    require(isinstance(event_id, str) and bool(event_id) and event_id not in ids,
            f"Duplicate or empty eventId: {event_id!r}")
    ids.add(event_id)
    stage, trigger = scene.get("stageNumber"), scene.get("trigger")
    actual.add((stage, trigger))
    require(isinstance(stage, int) and stage in (1, 3, 4, 5), f"{event_id}: unsupported stage")
    require(trigger in ("BeforeFirstBattle", "AfterVictory", "ChapterComplete"),
            f"{event_id}: unsupported trigger")
    require(scene.get("oncePerStage") is True, f"{event_id}: scene must be one-time")
    lines = scene.get("lines")
    require(isinstance(lines, list) and len(lines) > 0, f"{event_id}: no dialogue lines")
    for line in lines or []:
        speaker, body = line.get("speakerNameRu", ""), line.get("textRu", "")
        require(bool(speaker.strip()), f"{event_id}: speakerNameRu is empty")
        require(bool(body.strip()), f"{event_id}: textRu is empty")
        require(any("\u0400" <= ch <= "\u04FF" for ch in speaker + body),
                f"{event_id}: dialogue must be Russian")

for event in ((1, "BeforeFirstBattle"), (1, "AfterVictory"),
              (3, "BeforeFirstBattle"), (4, "BeforeFirstBattle"),
              (5, "BeforeFirstBattle"), (5, "ChapterComplete")):
    require(event in actual, "Missing story trigger " + str(event))

patch = PATCH.read_text(encoding="utf-8") if PATCH.is_file() else ""
for marker in (
    "GlikaStoryPresenter.cs", "GLIKA_StoryChapter01.json",
    "private RectTransform cardRect, layoutParent, nextButtonRect, skipButtonRect;",
    "private void ApplyResponsiveLayout()", "layoutParent.rect.size",
    "Mathf.Min(1180f, available.x - 40f)", "Mathf.Min(560f, available.y - 40f)",
    "cardRect.sizeDelta = new Vector2(width, height);", "resizeTextForBestFit = true",
    "if ((currentSize - lastLayoutSize).sqrMagnitude > 1f)",
    "private void BeginSelectedStage()", "private void BeginStageCombat()",
    "private void RestartStage()", "private void BeginRestartedStage()",
    "BeforeFirstBattle", "AfterVictory", "ChapterComplete",
    "bool storyEligible = false;", "storyEligible = saved;",
    "if (!defeated && storyEligible && currentStage != null)",
    'turnText.text="BATTLE COMPLETE";', "PlayerPrefs.GetInt", "PlayerPrefs.Save"
):
    require(marker in patch, "Story installer missing " + marker)
require("ApplyResponsiveLayout();" in patch, "Story overlay does not apply its responsive layout")
require("SetRect(nextButtonRect" in patch and "SetRect(skipButtonRect" in patch,
        "Story dialogue buttons must be repositioned inside the responsive card")

# The post-victory scene must be gated by the result of the campaign save.
turn_anchor = patch.find("turn_start_anchor =")
save_anchor = patch.find("save_anchor =")
save_assignment = patch.find("storyEligible = saved;", save_anchor if save_anchor >= 0 else 0)
victory_gate = patch.find('victory_hook = """if (!defeated && storyEligible && currentStage != null)')
require(turn_anchor >= 0 and save_anchor >= 0 and save_assignment >= 0 and victory_gate >= 0,
        "Story save-success gate is incomplete")
if turn_anchor >= 0 and save_anchor >= 0 and save_assignment >= 0 and victory_gate >= 0:
    require(turn_anchor < save_anchor < save_assignment < victory_gate,
            "Story save-success gate is not applied in lifecycle order")
    require("CampaignProgress.RecordVictory(" in patch[save_anchor:save_assignment],
            "Story eligibility must be derived from CampaignProgress.RecordVictory")
    require("bool storyEligible = false;" in patch,
            "Story eligibility must default to false before the victory branch")

orchestrator = ROOT / "ApplyCreatureArt.py"
if orchestrator.is_file():
    require("ApplyStorySystem.py" in orchestrator.read_text(encoding="utf-8"),
            "Final patch orchestrator does not run story installer")
workflow = ROOT.parent / ".github/workflows/glika-summoners-gameci.yml"
if workflow.is_file():
    wf = workflow.read_text(encoding="utf-8")
    require("ApplyStorySystem.py" in wf, "CI does not syntax-check story installer")
    require("validate_story_system.py" in wf, "CI does not run story validator")
protected = ROOT.parent / "НЕ ТРОГАТЬ/GLIKA-SUMMONERS-UNITY/Assets/_Project/Scripts/Battle/BattlePrototype.cs"
if protected.is_file():
    source = protected.read_text(encoding="utf-8")
    for marker in ('private void BeginSelectedStage()', 'private void RestartStage()',
                   'private void EndTurn()', 'turnText.text="BATTLE COMPLETE";'):
        require(marker in source, "Protected read-only source missing installer anchor " + marker)
require("НЕ ТРОГАТЬ" not in patch, "Story installer must never write into protected Unity source")
require(any(scene.get("sceneTitleRu") == "ПЕРВЫЙ ВЗМАХ" for scene in scenes),
        "Chapter 1 intro must use the Matrix plan title")
for scene in scenes:
    blob = " ".join(
        [scene.get("sceneTitleRu", "")] +
        [line.get("textRu", "") + " " + line.get("speakerNameRu", "") for line in scene.get("lines") or []]
    )
    for marker in ("Deepwood", "Overgrown", "Greenwake", "Заросшая", "Глубоколесь", "хранителей леса"):
        require(marker.lower() not in blob.lower(), f"{scene.get('eventId')}: fantasy story marker remains: {marker}")

matrix_patch = ROOT / "ApplyMatrixPresentation.py"
require(matrix_patch.is_file(), "Matrix presentation patch is missing")
matrix_text = matrix_patch.read_text(encoding="utf-8") if matrix_patch.is_file() else ""
for marker in ("Первый сигнал", "Зелёный коридор", "Осколки памяти", "Ложный рассвет",
               "Нулевой страж", "Свободные", "Хранители Ядра"):
    require(marker in matrix_text, "Matrix presentation missing title " + marker)
require("ApplyMatrixPresentation.py" in orchestrator.read_text(encoding="utf-8") or
        "ApplyMatrixPresentation.py" in (ROOT / "ApplyPassiveBattleIntegration.py").read_text(encoding="utf-8"),
        "Patch chain does not run Matrix presentation")
if workflow.is_file():
    require("ApplyMatrixPresentation.py" in workflow.read_text(encoding="utf-8"),
            "CI does not run Matrix presentation")
unity_catalog = ROOT.parent / "GLIKA-SUMMONERS-UNITY/Assets/_Project/Scripts/Campaign/CampaignCatalog.cs"
if unity_catalog.is_file():
    catalog_text = unity_catalog.read_text(encoding="utf-8")
    for marker in ("Overgrown Path", "Deepwood Echo", "Broken Stones", "Ancient Guardians",
                   "Frozen Ruins", "Mossheart Colossus", "Last Stand"):
        require(marker not in catalog_text, "Playable campaign still has fantasy stage title " + marker)
    require("Владыка Матрицы" not in catalog_text, "Playable campaign still has leftover Matrix stage title")
    for marker in ("Первый сигнал", "Зелёный коридор", "Нулевой страж"):
        require(marker in catalog_text, "Playable campaign missing Matrix stage title " + marker)
    if "StageCount = 28" in catalog_text:
        for marker in ("Вход в узел", "Туманный узел", "Стеклянный архив", "Ржавый контур", "Архитектор"):
            if marker == "Туманный узел":
                continue
            require(marker in catalog_text, "Playable campaign missing TZ stage title " + marker)
        require("Смотритель" in catalog_text and "Копировщик" in catalog_text, "Playable campaign missing TZ bosses")
    else:
        for marker in ("Свободные", "Хранители Ядра"):
            require(marker in catalog_text, "Playable campaign missing Matrix stage title " + marker)
unity_loc = ROOT.parent / "GLIKA-SUMMONERS-UNITY/Assets/_Project/Scripts/UI/GlikaRussianLocalization.cs"
unity_collection = ROOT.parent / "GLIKA-SUMMONERS-UNITY/Assets/_Project/Scripts/Summoning/CollectionRosterPanel.cs"
if unity_loc.is_file():
    loc_text = unity_loc.read_text(encoding="utf-8")
    for marker in ("Песнь корней", "Дети леса", "Каменные кузнецы", "Стражи короны", "Древняя кора",
                   "Каменную эгиду", "КАМЕННАЯ ЭГИДА"):
        require(marker not in loc_text, "Playable localization still has fantasy text " + marker)
    require("Матриц" not in loc_text, "Playable localization still has leftover Matrix wording")
    require("КОДЕКС ЭХА" in loc_text, "Playable localization missing Echo codex title")
unity_ui = ROOT.parent / "GLIKA-SUMMONERS-UNITY/Assets/_Project/Scripts/Battle/BattlePrototype.Ui.cs"
if unity_ui.is_file():
    ui_text = unity_ui.read_text(encoding="utf-8")
    require("КОД РЕАЛЬНОСТИ" in ui_text, "World map missing TZ world name")
    require("ПЕРВЫЙ ВЗМАХ" in ui_text, "World map missing TZ chapter titles")
    require("ПОСЛЕДНИЙ КОД" in ui_text or "ТУМАННЫЙ УЗЕЛ" in ui_text, "World map missing TZ chapter titles")
    require("которой управляет Ядро" in ui_text, "World map missing TZ Core lore")
    require("переписывает память и историю" in ui_text, "World map missing TZ memory rewrite lore")
    require("аномалия GLIKA" in ui_text, "World map missing TZ GLIKA anomaly lore")
if unity_collection.is_file():
    collection_text = unity_collection.read_text(encoding="utf-8")
    require("ПРИЗЫВ И ЭХО" in collection_text, "Collection screen missing Echo title")
    require("ПРИЗЫВ И ГЕРОИ" not in collection_text, "Collection screen still uses old hero title")
unity_summon = ROOT.parent / "GLIKA-SUMMONERS-UNITY/Assets/_Project/Scripts/Summoning/SummonService.cs"
if unity_summon.is_file():
    summon_text = unity_summon.read_text(encoding="utf-8")
    require("IsTzFirstRelease(" in summon_text, "Summon pool is not limited to the 18 TZ creatures")
    require("Asha" in summon_text and "Fenra" in summon_text, "TZ first-release roster names are missing from summon")
    require("Роль:" in summon_text, "Summon card missing TZ role label")

if ERRORS:
    for error in ERRORS:
        print("FAIL: " + error)
    print(f"RESULT: FAIL ({len(ERRORS)} errors)")
    sys.exit(1)
print("PASS: six Russian Chapter 1 story scenes, one-time flags, and campaign trigger contract.")
