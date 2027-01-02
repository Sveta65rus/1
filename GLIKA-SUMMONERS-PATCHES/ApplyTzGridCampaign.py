#!/usr/bin/env python3
"""Install chapter II-V player-grid campaign from owner TZ data.

Chapter I stays 5-Echo ATB. Stages 6-28 use the grid runtime, exact credits/cores,
and the supplied dialogues. No extra story lines or unnamed balance numbers.
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

PATCH = Path(__file__).resolve().parent
PROJECT = PATCH.parent / "GLIKA-SUMMONERS-UNITY"
DATA = PATCH / "Data" / "TzGridCampaign.v1.json"
RESOURCE = PROJECT / "Assets/Resources/GLIKA_TzGridCampaign.json"
RUNTIME_SRC = PATCH / "Redesign" / "GlikaGridCampaign.cs"
RUNTIME = PROJECT / "Assets/_Project/Scripts/Campaign/GlikaGridCampaign.cs"
CATALOG = PROJECT / "Assets/_Project/Scripts/Campaign/CampaignCatalog.cs"
BATTLE = PROJECT / "Assets/_Project/Scripts/Battle/BattlePrototype.cs"
UI = PROJECT / "Assets/_Project/Scripts/Battle/BattlePrototype.Ui.cs"
STORY = PROJECT / "Assets/_Project/Scripts/Campaign/GlikaStoryPresenter.cs"

CATALOG_CS = r'''namespace Glika.Summoners
{
    public static class CampaignCatalog
    {
        public const int StageCount = 28;
        private static readonly CampaignStageDefinition[] stages = BuildStages();
        public static System.Collections.Generic.IReadOnlyList<CampaignStageDefinition> Stages => stages;

        public static CampaignStageDefinition GetStage(int stageNumber)
        {
            return stageNumber < 1 || stageNumber > stages.Length ? null : stages[stageNumber - 1];
        }

        private static CampaignStageDefinition[] BuildStages()
        {
            return new[]
            {
                Stage(1, "Первый сигнал", "emerald_valley", new[] { "CINDER" }, false, "", 60, 40),
                Stage(2, "Зелёный коридор", "emerald_valley", new[] { "MOSS", "CINDER" }, false, "", 75, 50),
                Stage(3, "Осколки памяти", "emerald_valley", new[] { "BASALT", "MOSS" }, false, "", 90, 60),
                Stage(4, "Ложный рассвет", "emerald_valley", new[] { "GLACIER", "CINDER", "MOSS" }, false, "", 110, 75),
                Stage(5, "Нулевой страж", "emerald_valley", new[] { "CINDER", "MOSS", "BASALT" }, true, "CINDER_ALPHA", 180, 130),
                Stage(6, "Вход в узел", "deepwood", new[] { "CINDER" }, false, "", 80, 0),
                Stage(7, "Патруль", "deepwood", new[] { "CINDER" }, false, "", 100, 0),
                Stage(8, "Мост", "deepwood", new[] { "CINDER" }, false, "", 120, 0),
                Stage(9, "Серверная", "deepwood", new[] { "CINDER" }, false, "", 150, 0),
                Stage(10, "Засада", "deepwood", new[] { "CINDER" }, false, "", 180, 0),
                Stage(11, "Смотритель", "deepwood", new[] { "CINDER" }, true, "MOSSHEART_COLOSSUS", 300, 0),
                Stage(12, "Стеклянный архив", "frozen_ruins", new[] { "CINDER" }, false, "", 50, 0),
                Stage(13, "Лазерный зал", "frozen_ruins", new[] { "CINDER" }, false, "", 110, 0),
                Stage(14, "Копии", "frozen_ruins", new[] { "CINDER" }, false, "", 140, 0),
                Stage(15, "Переключатели", "frozen_ruins", new[] { "CINDER" }, false, "", 160, 0),
                Stage(16, "Побег", "frozen_ruins", new[] { "CINDER" }, false, "", 180, 0),
                Stage(17, "Копировщик", "frozen_ruins", new[] { "CINDER" }, true, "MATRIX_SOVEREIGN", 350, 0),
                Stage(18, "Ржавый контур", "emerald_valley", new[] { "CINDER" }, false, "", 60, 0),
                Stage(19, "Конвейер", "emerald_valley", new[] { "CINDER" }, false, "", 130, 0),
                Stage(20, "Плавун", "emerald_valley", new[] { "CINDER" }, true, "CINDER_ALPHA", 200, 0),
                Stage(21, "Реактор", "emerald_valley", new[] { "CINDER" }, false, "", 220, 0),
                Stage(22, "Плавун-старший", "emerald_valley", new[] { "CINDER" }, true, "MOSSHEART_COLOSSUS", 400, 0),
                Stage(23, "Ядро", "frozen_ruins", new[] { "CINDER" }, false, "", 70, 0),
                Stage(24, "Зал отражений", "frozen_ruins", new[] { "CINDER" }, false, "", 150, 0),
                Stage(25, "Финальный пульт", "frozen_ruins", new[] { "CINDER" }, false, "", 200, 0),
                Stage(26, "Арена", "frozen_ruins", new[] { "CINDER" }, false, "", 250, 0),
                Stage(27, "Архитектор", "frozen_ruins", new[] { "CINDER" }, true, "MATRIX_SOVEREIGN", 500, 0),
                Stage(28, "Выбор", "frozen_ruins", new[] { "CINDER" }, false, "", 0, 0)
            };
        }

        private static CampaignStageDefinition Stage(int number, string title, string arena, string[] enemies,
            bool boss, string bossId, int gold, int experience)
        {
            int chapter = number <= 5 ? 1 : number <= 11 ? 2 : number <= 17 ? 3 : number <= 22 ? 4 : 5;
            return new CampaignStageDefinition(chapter, number, title, arena, enemies, boss, bossId, gold, experience);
        }
    }
}
'''


def replace_once(source: str, old: str, new: str, label: str) -> str:
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"TzGridCampaign: expected exactly one {label}, found {count}")
    return source.replace(old, new, 1)


def require_data() -> dict:
    catalog = json.loads(DATA.read_text(encoding="utf-8"))
    if catalog.get("schemaVersion") != 1:
        raise SystemExit("TzGridCampaign: schemaVersion must be 1")
    if catalog.get("playerHpBase") != 30 or catalog.get("basicAttack") != 4:
        raise SystemExit("TzGridCampaign: player balance numbers drifted from TZ")
    stages = catalog.get("stages") or []
    if [item.get("n") for item in stages] != list(range(6, 29)):
        raise SystemExit("TzGridCampaign: stages 6-28 are required")
    scenes = catalog.get("scenes") or []
    expected = {
        6: "Туман здесь не природный. Это старый протокол сокрытия. Если свяжешь двух врагов — они начнут глушить друг друга.",
        12: "Каждая копия — это чей-то страх. Копировщик не создаёт врагов, он их вспоминает.",
        18: "Конвейер не остановишь. Но можно переписать его на себя — и он начнёт давить своих.",
        23: "Ты стёр мой архив, переписал конвейер, связал реактор. Но ядро — это не система. Это выбор.",
        28: "Ты выбрал… стереть или переписать?",
    }
    by_stage = {scene.get("stageNumber"): scene for scene in scenes}
    for stage, line in expected.items():
        scene = by_stage.get(stage)
        texts = [row.get("textRu") for row in (scene or {}).get("lines") or []]
        if line not in texts:
            raise SystemExit("TzGridCampaign: missing owner dialogue for stage " + str(stage))
    ambush = next(item for item in stages if item["n"] == 10)
    if len(ambush.get("wave0") or []) != 3:
        raise SystemExit("TzGridCampaign: ambush wave 1 must contain 3 drones")
    return catalog


if not PROJECT.is_dir():
    raise SystemExit("TzGridCampaign: disposable Unity copy is missing")
require_data()
RESOURCE.parent.mkdir(parents=True, exist_ok=True)
shutil.copyfile(DATA, RESOURCE)
RUNTIME.parent.mkdir(parents=True, exist_ok=True)
shutil.copyfile(RUNTIME_SRC, RUNTIME)
CATALOG.write_text(CATALOG_CS, encoding="utf-8")

battle = BATTLE.read_text(encoding="utf-8")
hook = """            if (currentStage != null && GlikaGridCampaign.IsGridStage(currentStage.StageNumber))
            {
                GlikaGridCampaign.Play(safeAreaRoot, currentStage.StageNumber, OnGridStageFinished);
                return;
            }
"""
if "GlikaGridCampaign.Play(" not in battle:
    battle = replace_once(
        battle,
        "        private void BeginStageCombat()\n        {\n            BuildCombatants();",
        "        private void BeginStageCombat()\n        {\n" + hook + "            BuildCombatants();",
        "begin stage combat grid hook",
    )
    if "        private void BeginRestartedStage()\n        {\n            BuildCombatants();" in battle:
        battle = replace_once(
            battle,
            "        private void BeginRestartedStage()\n        {\n            BuildCombatants();",
            "        private void BeginRestartedStage()\n        {\n" + hook + "            BuildCombatants();",
            "begin restarted stage grid hook",
        )
    if "private void OnGridStageFinished(" not in battle:
        battle = replace_once(
            battle,
            "        private void BeginStageCombat()",
            """        private void OnGridStageFinished(bool won)
        {
            battleStarted = false;
            battleOver = false;
            if (pauseButton != null) pauseButton.gameObject.SetActive(false);
            if (continueButton != null) continueButton.gameObject.SetActive(false);
            RefreshHud();
        }

        private void BeginStageCombat()""",
            "grid finish callback",
        )
    BATTLE.write_text(battle, encoding="utf-8")

if STORY.is_file():
    story = STORY.read_text(encoding="utf-8")
    old = '''            TextAsset asset = Resources.Load<TextAsset>("GLIKA_StoryChapter01");
            if (asset == null) return false;
            GlikaStoryCatalog catalog = JsonUtility.FromJson<GlikaStoryCatalog>(asset.text);
            if (catalog == null || catalog.schemaVersion != 1 || catalog.scenes == null) return false;
            GlikaStoryScene selected = null;
            foreach (GlikaStoryScene candidate in catalog.scenes)
                if (candidate != null && candidate.stageNumber == stageNumber &&
                    string.Equals(candidate.trigger, trigger, StringComparison.Ordinal)) { selected = candidate; break; }'''
    new = '''            GlikaStoryScene selected = FindScene("GLIKA_StoryChapter01", stageNumber, trigger);
            if (selected == null) selected = FindScene("GLIKA_TzGridCampaign", stageNumber, trigger);'''
    if "FindScene(\"GLIKA_TzGridCampaign\"" not in story:
        if old not in story:
            raise SystemExit("TzGridCampaign: story presenter anchor missing")
        story = story.replace(old, new, 1)
        helper = '''
        private static GlikaStoryScene FindScene(string resource, int stageNumber, string trigger)
        {
            TextAsset asset = Resources.Load<TextAsset>(resource);
            if (asset == null) return null;
            GlikaStoryCatalog catalog = JsonUtility.FromJson<GlikaStoryCatalog>(asset.text);
            if (catalog == null || catalog.schemaVersion != 1 || catalog.scenes == null) return null;
            foreach (GlikaStoryScene candidate in catalog.scenes)
                if (candidate != null && candidate.stageNumber == stageNumber &&
                    string.Equals(candidate.trigger, trigger, StringComparison.Ordinal)) return candidate;
            return null;
        }

'''
        story = story.replace("        public static bool TryShow(", helper + "        public static bool TryShow(", 1)
        STORY.write_text(story, encoding="utf-8")

if UI.is_file():
    ui = UI.read_text(encoding="utf-8")
    replacements = (
        ('string[] chapterNames = { "I  ПЕРВЫЙ ВЗМАХ", "II  СВОБОДНЫЕ", "III  ХРАНИТЕЛИ ЯДРА", "IV  РАЗЛОМ", "V  ПОСЛЕДНИЙ КОД" };',
         'string[] chapterNames = { "I  ПЕРВЫЙ ВЗМАХ", "II  ТУМАННЫЙ УЗЕЛ", "III  СТЕКЛЯННЫЙ АРХИВ", "IV  РЖАВЫЙ КОНТУР", "V  ЯДРО" };'),
        ('case 2: return "СВОБОДНЫЕ";\n                case 3: return "ХРАНИТЕЛИ ЯДРА";\n                case 4: return "РАЗЛОМ";\n                default: return "ПОСЛЕДНИЙ КОД";',
         'case 2: return "ТУМАННЫЙ УЗЕЛ";\n                case 3: return "СТЕКЛЯННЫЙ АРХИВ";\n                case 4: return "РЖАВЫЙ КОНТУР";\n                default: return "ЯДРО";'),
        ('case 2: return "Собирает отряд и разрушает узлы контроля";\n                case 3: return "Узнаёт о правителях областей цифрового мира";\n                case 4: return "Реальность распадается, появляются новые правила боя";\n                default: return "Встреча с Ядром и финальный выбор";',
         'case 2: return "Туман здесь не природный. Это старый протокол сокрытия.";\n                case 3: return "Каждая копия — это чей-то страх.";\n                case 4: return "Конвейер не остановишь.";\n                default: return "Ядро покажет, кем ты стал.";'),
        ('"Взлом закрывает умение на 1 ход. Перезапись снижает защиту или усиливает союзника. Глитч даёт заранее описанный эффект. Сеть усиливает отряд. Стирание — сильный завершающий удар."',
         '"Сеть связывает врагов. Маскировка снимает агро на 1 ход. Глитч: 25% промаха на 1 ход. Перезапись бьёт в противоположность. Импульс сокращает путь. Стирание снимает щит и копии. Перехват: 30% украсть 1 энергию."'),
        ('bool open = chapter == 1 || (chapter == 2 && unlocked >= 6) || (chapter == 3 && unlocked >= 11);',
         'bool open = chapter == 1 || (chapter == 2 && unlocked >= 6) || (chapter == 3 && unlocked >= 12) || (chapter == 4 && unlocked >= 18) || (chapter == 5 && unlocked >= 23);'),
        ('chapterButtons[i].interactable = open || chapter >= 4;',
         'chapterButtons[i].interactable = open;'),
        ('''            if (chapter >= 4)
            {
                WriteLog(ChapterTitle(chapter) + ". " + ChapterHint(chapter) + ". Этапы этой главы ещё не открыты.");
                if (mapHintText != null) mapHintText.text = "Люди живут внутри цифровой реальности, которой управляет Ядро. Оно переписывает память и историю. В мире появляется аномалия GLIKA, чей знак — бабочка. " + ChapterHint(chapter);
                return;
            }
            int start = chapter == 1 ? 1 : chapter == 2 ? 6 : 11;''',
         '''            int start = chapter == 1 ? 1 : chapter == 2 ? 6 : chapter == 3 ? 12 : chapter == 4 ? 18 : 23;'''),
        ('"Награда: " + currentStage.GoldReward + " золота, " + currentStage.ExperienceReward + " опыта"',
         '"Награда: " + currentStage.GoldReward + " кредитов"'),
        ('progressText.text = "Уровень " + CampaignProgress.PlayerLevel + "   •   Золото " + gold + "   •   " +',
         'progressText.text = "Уровень " + CampaignProgress.PlayerLevel + "   •   Кредиты " + gold + "   •   Ядра " + PlayerPrefs.GetInt("GLIKA_TZ_CORES", 0) + "   •   " +'),
    )
    for old, new in replacements:
        if old in ui:
            ui = ui.replace(old, new, 1)
    if "ТУМАННЫЙ УЗЕЛ" not in ui:
        raise SystemExit("TzGridCampaign: chapter II-V titles were not installed on the world map")
    UI.write_text(ui, encoding="utf-8")

print("Installed TZ chapter II-V grid campaign, dialogues, credits and cores.")
