#!/usr/bin/env python3
"""Install chapter II-V catalog, unlocks, credits and cores into the disposable Unity copy."""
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
STAGE_DEF = PROJECT / "Assets/_Project/Scripts/Campaign/CampaignStageDefinition.cs"
PROGRESS = PROJECT / "Assets/_Project/Scripts/Campaign/CampaignProgress.cs"
UI_PATCH = PATCH / "Redesign" / "BattlePrototype.Ui.cs"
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
                Stage(1, "Первый сигнал", "emerald_valley", new[] { "CINDER" }, false, "", 60, 40, 0, 0),
                Stage(2, "Зелёный коридор", "emerald_valley", new[] { "MOSS", "CINDER" }, false, "", 75, 50, 0, 0),
                Stage(3, "Осколки памяти", "emerald_valley", new[] { "BASALT", "MOSS" }, false, "", 90, 60, 0, 0),
                Stage(4, "Ложный рассвет", "emerald_valley", new[] { "GLACIER", "CINDER", "MOSS" }, false, "", 110, 75, 0, 0),
                Stage(5, "Нулевой страж", "emerald_valley", new[] { "CINDER", "MOSS", "BASALT" }, true, "CINDER_ALPHA", 180, 130, 0, 0),
                Stage(6, "Вход в узел", "deepwood", new string[0], false, "", 0, 0, 80, 1),
                Stage(7, "Патруль", "deepwood", new string[0], false, "", 0, 0, 100, 0),
                Stage(8, "Мост", "deepwood", new string[0], false, "", 0, 0, 120, 1),
                Stage(9, "Серверная", "deepwood", new string[0], false, "", 0, 0, 150, 0),
                Stage(10, "Засада", "deepwood", new string[0], false, "", 0, 0, 180, 1),
                Stage(11, "Смотритель", "deepwood", new string[0], true, "", 0, 0, 300, 2),
                Stage(12, "Архив", "frozen_ruins", new string[0], false, "", 0, 0, 50, 0),
                Stage(13, "Лазерный зал", "frozen_ruins", new string[0], false, "", 0, 0, 110, 0),
                Stage(14, "Копии", "frozen_ruins", new string[0], false, "", 0, 0, 140, 1),
                Stage(15, "Ядро архива", "frozen_ruins", new string[0], false, "", 0, 0, 160, 0),
                Stage(16, "Побег", "frozen_ruins", new string[0], false, "", 0, 0, 180, 1),
                Stage(17, "Копировщик", "frozen_ruins", new string[0], true, "", 0, 0, 350, 2),
                Stage(18, "Спуск", "emerald_valley", new string[0], false, "", 0, 0, 60, 0),
                Stage(19, "Конвейер", "emerald_valley", new string[0], false, "", 0, 0, 130, 0),
                Stage(20, "Свалка", "emerald_valley", new string[0], true, "", 0, 0, 200, 1),
                Stage(21, "Реактор", "emerald_valley", new string[0], false, "", 0, 0, 220, 1),
                Stage(22, "Плавун-старший", "emerald_valley", new string[0], true, "", 0, 0, 400, 2),
                Stage(23, "Внешний контур", "frozen_ruins", new string[0], false, "", 0, 0, 70, 0),
                Stage(24, "Зал отражений", "frozen_ruins", new string[0], false, "", 0, 0, 150, 0),
                Stage(25, "финальная головоломка", "frozen_ruins", new string[0], false, "", 0, 0, 200, 1),
                Stage(26, "Арена", "frozen_ruins", new string[0], false, "", 0, 0, 250, 1),
                Stage(27, "Архитектор", "frozen_ruins", new string[0], true, "", 0, 0, 500, 3),
                Stage(28, "Эпилог", "frozen_ruins", new string[0], false, "", 0, 0, 0, 0)
            };
        }

        private static CampaignStageDefinition Stage(int number, string title, string arena, string[] enemies,
            bool boss, string bossId, int gold, int experience, int credits, int cores)
        {
            int chapter = number <= 5 ? 1 : number <= 11 ? 2 : number <= 17 ? 3 : number <= 22 ? 4 : 5;
            return new CampaignStageDefinition(chapter, number, title, arena, enemies, boss, bossId, gold, experience, credits, cores);
        }
    }
}
'''

STAGE_DEF_CS = r'''using System;
using UnityEngine;

namespace Glika.Summoners
{
    [Serializable]
    public sealed class CampaignStageDefinition
    {
        public int Chapter;
        public int StageNumber;
        public string Title;
        public string ArenaId;
        public string[] EnemyIds;
        public bool IsBossStage;
        public string BossId;
        public int GoldReward;
        public int ExperienceReward;
        public int CreditReward;
        public int CoreReward;

        public CampaignStageDefinition(int chapter, int stageNumber, string title, string arenaId,
            string[] enemyIds, bool isBossStage, string bossId, int goldReward, int experienceReward)
            : this(chapter, stageNumber, title, arenaId, enemyIds, isBossStage, bossId, goldReward, experienceReward, 0, 0)
        {
        }

        public CampaignStageDefinition(int chapter, int stageNumber, string title, string arenaId,
            string[] enemyIds, bool isBossStage, string bossId, int goldReward, int experienceReward,
            int creditReward, int coreReward)
        {
            Chapter = chapter; StageNumber = stageNumber; Title = title; ArenaId = arenaId;
            EnemyIds = enemyIds ?? Array.Empty<string>(); IsBossStage = isBossStage;
            BossId = bossId ?? string.Empty; GoldReward = Mathf.Max(0, goldReward);
            ExperienceReward = Mathf.Max(0, experienceReward);
            CreditReward = Mathf.Max(0, creditReward);
            CoreReward = Mathf.Max(0, coreReward);
        }
    }
}
'''


def replace_once(source: str, old: str, new: str, label: str) -> str:
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"ApplyTzGridCampaign: expected exactly one {label}, found {count}")
    return source.replace(old, new, 1)


def require_data() -> dict:
    catalog = json.loads(DATA.read_text(encoding="utf-8"))
    if catalog.get("schemaVersion") != 1:
        raise SystemExit("ApplyTzGridCampaign: schemaVersion must be 1")
    stages = catalog.get("stages") or []
    if [item.get("n") for item in stages] != list(range(6, 29)):
        raise SystemExit("ApplyTzGridCampaign: stages 6-28 are required")
    return catalog


def patch_progress(text: str) -> str:
    if "public int SaveVersion = 6;" in text:
        text = replace_once(text, "public int SaveVersion = 6;", "public int SaveVersion = 7;", "save version field")
    if "public int CreditBalance;" not in text:
        text = replace_once(
            text,
            "        public int GoldBalance;\n",
            "        public int GoldBalance;\n        public int CreditBalance;\n        public int CoreBalance;\n",
            "credit and core balances",
        )
    if "public int[] SkillLevels" not in text:
        text = replace_once(
            text,
            "        public int CoreBalance;\n",
            "        public int CoreBalance;\n        public int[] SkillLevels = Array.Empty<int>();\n        public bool EraseUnlocked;\n        public string GridEnding = string.Empty;\n        public int HiddenCoreMask;\n",
            "skill save fields",
        )
    if "public int HiddenCoreMask;" not in text:
        text = replace_once(
            text,
            "        public string GridEnding = string.Empty;\n",
            "        public string GridEnding = string.Empty;\n        public int HiddenCoreMask;\n",
            "hidden core save mask",
        )
    if "if (stageNumber <= 5)" not in text:
        old_victory = '''            if (firstClear)
            {
                current.TotalGoldEarned = SaturatingAdd(current.TotalGoldEarned, goldEarned);
                current.GoldBalance = SaturatingAdd(current.GoldBalance, goldEarned);
                current.TotalExperienceEarned = SaturatingAdd(current.TotalExperienceEarned, experienceEarned);
                AwardCreatureExperience(experienceEarned);
            }'''
        new_victory = '''            if (firstClear)
            {
                if (stageNumber <= 5)
                {
                    current.TotalGoldEarned = SaturatingAdd(current.TotalGoldEarned, goldEarned);
                    current.GoldBalance = SaturatingAdd(current.GoldBalance, goldEarned);
                    current.TotalExperienceEarned = SaturatingAdd(current.TotalExperienceEarned, experienceEarned);
                    AwardCreatureExperience(experienceEarned);
                }
                else
                {
                    CampaignStageDefinition gridStage = CampaignCatalog.GetStage(stageNumber);
                    int credits = gridStage == null ? 0 : gridStage.CreditReward;
                    int cores = gridStage == null ? 0 : gridStage.CoreReward;
                    current.CreditBalance = SaturatingAdd(current.CreditBalance, credits);
                    current.CoreBalance = SaturatingAdd(current.CoreBalance, cores);
                    if (gridStage != null && gridStage.StageNumber == 11)
                        current.EraseUnlocked = true;
                }
            }'''
        text = replace_once(text, old_victory, new_victory, "first-clear credit/core grant")
    elif "current.EraseUnlocked = true;" not in text:
        text = replace_once(
            text,
            "                    current.CoreBalance = SaturatingAdd(current.CoreBalance, cores);\n",
            "                    current.CoreBalance = SaturatingAdd(current.CoreBalance, cores);\n                    if (gridStage != null && gridStage.StageNumber == 11)\n                        current.EraseUnlocked = true;\n",
            "erase unlock after Смотритель",
        )
    if "loaded.SaveVersion != 6) return;" in text:
        text = replace_once(
            text,
            "            if (loaded.SaveVersion != 6) return;",
            '''            if (loaded.SaveVersion == 6)
            {
                loaded.CreditBalance = Mathf.Max(0, loaded.CreditBalance);
                loaded.CoreBalance = Mathf.Max(0, loaded.CoreBalance);
                loaded.SkillLevels = NormalizeSkillLevels(loaded.SkillLevels);
                loaded.SaveVersion = 7;
            }
            if (loaded.SaveVersion != 7) return;''',
            "save migration to version 7",
        )
    if "loaded.SkillLevels = NormalizeSkillLevels(loaded.SkillLevels);" not in text:
        text = replace_once(
            text,
            "                loaded.SaveVersion = 7;",
            "                loaded.SkillLevels = NormalizeSkillLevels(loaded.SkillLevels);\n                loaded.SaveVersion = 7;",
            "normalize skills on migrate",
        )
    if "loaded.CreditBalance = Mathf.Max(0, loaded.CreditBalance);" not in text:
        text = replace_once(
            text,
            "loaded.GoldBalance = Mathf.Max(0, loaded.GoldBalance);",
            "loaded.GoldBalance = Mathf.Max(0, loaded.GoldBalance);\n            loaded.CreditBalance = Mathf.Max(0, loaded.CreditBalance);\n            loaded.CoreBalance = Mathf.Max(0, loaded.CoreBalance);",
            "clamp credit and core balances",
        )
    if "            loaded.SkillLevels = NormalizeSkillLevels(loaded.SkillLevels);\n            loaded.TotalExperienceEarned" not in text:
        text = replace_once(
            text,
            "            loaded.CoreBalance = Mathf.Max(0, loaded.CoreBalance);\n            loaded.TotalExperienceEarned = Mathf.Max(0, loaded.TotalExperienceEarned);",
            "            loaded.CoreBalance = Mathf.Max(0, loaded.CoreBalance);\n            loaded.SkillLevels = NormalizeSkillLevels(loaded.SkillLevels);\n            loaded.TotalExperienceEarned = Mathf.Max(0, loaded.TotalExperienceEarned);",
            "normalize skills after load",
        )
    if "loaded.SaveVersion != 7)" not in text:
        text = replace_once(
            text,
            "loaded.SaveVersion != 5 && loaded.SaveVersion != 6)",
            "loaded.SaveVersion != 5 && loaded.SaveVersion != 6 && loaded.SaveVersion != 7)",
            "accept save version 7",
        )
    if "public static int CreditBalance" not in text:
        text = replace_once(
            text,
            "        public static int HighestCompletedStage => Current.HighestCompletedStage;\n",
            "        public static int HighestCompletedStage => Current.HighestCompletedStage;\n"
            "        public static int CreditBalance => Current.CreditBalance;\n"
            "        public static int CoreBalance => Current.CoreBalance;\n",
            "credit and core accessors",
        )
    if "public static int GetSkillLevel" not in text:
        text = replace_once(
            text,
            "        public static int CoreBalance => Current.CoreBalance;\n",
            '''        public static int CoreBalance => Current.CoreBalance;
        public static bool EraseUnlocked => Current.EraseUnlocked;
        public static int GetSkillLevel(string skill)
        {
            EnsureLoaded();
            int index = SkillIndex(skill);
            if (index < 0) return 1;
            Current.SkillLevels = NormalizeSkillLevels(Current.SkillLevels);
            return Current.SkillLevels[index];
        }
        public static bool TrySpendCreditsAndCores(int credits, int cores)
        {
            EnsureLoaded();
            if (credits < 0 || cores < 0 || Current.CreditBalance < credits || Current.CoreBalance < cores) return false;
            string previousJson = JsonUtility.ToJson(Current);
            Current.CreditBalance -= credits;
            Current.CoreBalance -= cores;
            if (Save()) return true;
            current = JsonUtility.FromJson<CampaignSaveData>(previousJson) ?? new CampaignSaveData();
            return false;
        }
        public static bool TryRaiseSkill(string skill)
        {
            EnsureLoaded();
            int index = SkillIndex(skill);
            if (index < 0) return false;
            Current.SkillLevels = NormalizeSkillLevels(Current.SkillLevels);
            if (Current.SkillLevels[index] >= 3) return false;
            Current.SkillLevels[index] += 1;
            return Save();
        }
        public static void SetGridEnding(string ending)
        {
            EnsureLoaded();
            Current.GridEnding = ending ?? string.Empty;
            Save();
        }
        public static string GridEnding
        {
            get { EnsureLoaded(); return Current.GridEnding ?? string.Empty; }
        }
        private static int SkillIndex(string skill)
        {
            if (skill == "Net") return 0;
            if (skill == "Stealth") return 1;
            if (skill == "Glitch") return 2;
            if (skill == "Rewrite") return 3;
            if (skill == "Impulse") return 4;
            if (skill == "Erase") return 5;
            if (skill == "Intercept") return 6;
            return -1;
        }
        private static int[] NormalizeSkillLevels(int[] levels)
        {
            var next = new int[7];
            for (int i = 0; i < 7; i++)
                next[i] = levels != null && i < levels.Length ? Mathf.Clamp(levels[i], 1, 3) : 1;
            return next;
        }
''',
            "skill save accessors",
        )
    if "public static string GridEnding" not in text:
        if "public static void SetGridEnding(string ending)" not in text:
            raise SystemExit("ApplyTzGridCampaign: SetGridEnding is missing")
        text = replace_once(
            text,
            '''        public static void SetGridEnding(string ending)
        {
            EnsureLoaded();
            Current.GridEnding = ending ?? string.Empty;
            Save();
        }
''',
            '''        public static void SetGridEnding(string ending)
        {
            EnsureLoaded();
            Current.GridEnding = ending ?? string.Empty;
            Save();
        }
        public static string GridEnding
        {
            get { EnsureLoaded(); return Current.GridEnding ?? string.Empty; }
        }
''',
            "saved grid ending accessor",
        )
    if "public static bool TryGrantHiddenCore" not in text:
        text = replace_once(
            text,
            '''        public static string GridEnding
        {
            get { EnsureLoaded(); return Current.GridEnding ?? string.Empty; }
        }
''',
            '''        public static string GridEnding
        {
            get { EnsureLoaded(); return Current.GridEnding ?? string.Empty; }
        }
        public static bool RecordGridVictory(int stageNumber, bool grantCores)
        {
            EnsureLoaded();
            bool firstClear = stageNumber > Current.HighestCompletedStage;
            bool saved = RecordVictory(stageNumber, 0, 0);
            if (!saved || grantCores || !firstClear) return saved;
            CampaignStageDefinition gridStage = CampaignCatalog.GetStage(stageNumber);
            int cores = gridStage == null ? 0 : gridStage.CoreReward;
            if (cores > 0)
            {
                Current.CoreBalance = Mathf.Max(0, Current.CoreBalance - cores);
                Save();
            }
            return true;
        }
        public static bool TryGrantHiddenCore(int stageNumber)
        {
            EnsureLoaded();
            int bit = stageNumber == 7 ? 1 : stageNumber == 15 ? 2 : stageNumber == 20 ? 4 : 0;
            if (bit == 0 || (Current.HiddenCoreMask & bit) != 0) return false;
            Current.HiddenCoreMask |= bit;
            Current.CoreBalance = SaturatingAdd(Current.CoreBalance, 1);
            return Save();
        }
        public static void AddCredits(int amount)
        {
            if (amount <= 0) return;
            EnsureLoaded();
            Current.CreditBalance = SaturatingAdd(Current.CreditBalance, amount);
            Save();
        }
''',
            "hidden core and intercept credit grants",
        )
    return text



def patch_ui(text: str) -> str:
    replacements = (
        ('string[] chapterNames = { "I  ПЕРВЫЙ ВЗМАХ", "II  СВОБОДНЫЕ", "III  ХРАНИТЕЛИ ЯДРА", "IV  РАЗЛОМ", "V  ПОСЛЕДНИЙ КОД" };',
         'string[] chapterNames = { "I  ПЕРВЫЙ ВЗМАХ", "II  ТУМАННЫЙ УЗЕЛ", "III  СТЕКЛЯННЫЙ АРХИВ", "IV  РЖАВЫЙ КОНТУР", "V  ЯДРО" };'),
        ('case 2: return "СВОБОДНЫЕ";\n                case 3: return "ХРАНИТЕЛИ ЯДРА";\n                case 4: return "РАЗЛОМ";\n                default: return "ПОСЛЕДНИЙ КОД";',
         'case 2: return "ТУМАННЫЙ УЗЕЛ";\n                case 3: return "СТЕКЛЯННЫЙ АРХИВ";\n                case 4: return "РЖАВЫЙ КОНТУР";\n                default: return "ЯДРО";'),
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
        ('''            int gold = CampaignProgress.Current.GoldBalance;
            int done = CampaignProgress.HighestCompletedStage;
            if (menu && currentStage != null && (shownStage != currentStage.StageNumber || shownGold != gold || shownDone != done))
            {
                shownStage = currentStage.StageNumber; shownGold = gold; shownDone = done;''',
         '''            int gold = CampaignProgress.Current.GoldBalance;
            int credits = CampaignProgress.CreditBalance;
            int purse = currentStage != null && currentStage.Chapter >= 2 ? credits : gold;
            int done = CampaignProgress.HighestCompletedStage;
            if (menu && currentStage != null && (shownStage != currentStage.StageNumber || shownGold != purse || shownDone != done))
            {
                shownStage = currentStage.StageNumber; shownGold = purse; shownDone = done;'''),
        ('''                stageRewardText.text = currentStage.StageNumber <= done ? "Пройдено" :
                    "Награда: " + currentStage.GoldReward + " кредитов";
                progressText.text = "Уровень " + CampaignProgress.PlayerLevel + "   •   Кредиты " + gold + "   •   Ядра " + PlayerPrefs.GetInt("GLIKA_TZ_CORES", 0) + "   •   " +
                    done + " / " + CampaignCatalog.StageCount;''',
         '''                if (currentStage.StageNumber <= done) stageRewardText.text = "Пройдено";
                else if (currentStage.Chapter >= 2)
                    stageRewardText.text = "Награда: " + currentStage.CreditReward + " кредитов" +
                        (currentStage.CoreReward > 0 ? ", " + currentStage.CoreReward + " ядер" : "");
                else
                    stageRewardText.text = "Награда: " + currentStage.GoldReward + " золота, " + currentStage.ExperienceReward + " опыта";
                progressText.text = currentStage.Chapter >= 2
                    ? "Уровень " + CampaignProgress.PlayerLevel + "   •   Кредиты " + credits +
                        "   •   Ядра " + CampaignProgress.CoreBalance + "   •   " +
                        done + " / " + CampaignCatalog.StageCount
                    : "Уровень " + CampaignProgress.PlayerLevel + "   •   Золото " + gold + "   •   " +
                        done + " / " + CampaignCatalog.StageCount;'''),
        ('''                stageRewardText.text = currentStage.StageNumber <= done ? "Пройдено" :
                    "Награда: " + currentStage.GoldReward + " золота, " + currentStage.ExperienceReward + " опыта";
                progressText.text = "Уровень " + CampaignProgress.PlayerLevel + "   •   Золото " + gold + "   •   " +
                    done + " / " + CampaignCatalog.StageCount;''',
         '''                if (currentStage.StageNumber <= done) stageRewardText.text = "Пройдено";
                else if (currentStage.Chapter >= 2)
                    stageRewardText.text = "Награда: " + currentStage.CreditReward + " кредитов" +
                        (currentStage.CoreReward > 0 ? ", " + currentStage.CoreReward + " ядер" : "");
                else
                    stageRewardText.text = "Награда: " + currentStage.GoldReward + " золота, " + currentStage.ExperienceReward + " опыта";
                progressText.text = currentStage.Chapter >= 2
                    ? "Уровень " + CampaignProgress.PlayerLevel + "   •   Кредиты " + credits +
                        "   •   Ядра " + CampaignProgress.CoreBalance + "   •   " +
                        done + " / " + CampaignCatalog.StageCount
                    : "Уровень " + CampaignProgress.PlayerLevel + "   •   Золото " + gold + "   •   " +
                        done + " / " + CampaignCatalog.StageCount;'''),
        ('''                progressText.text = currentStage.Chapter >= 2
                    ? "Уровень " + CampaignProgress.PlayerLevel + "   •   Кредиты " + credits + "   •   " +
                        done + " / " + CampaignCatalog.StageCount
                    : "Уровень " + CampaignProgress.PlayerLevel + "   •   Золото " + gold + "   •   " +
                        done + " / " + CampaignCatalog.StageCount;''',
         '''                progressText.text = currentStage.Chapter >= 2
                    ? "Уровень " + CampaignProgress.PlayerLevel + "   •   Кредиты " + credits +
                        "   •   Ядра " + CampaignProgress.CoreBalance + "   •   " +
                        done + " / " + CampaignCatalog.StageCount
                    : "Уровень " + CampaignProgress.PlayerLevel + "   •   Золото " + gold + "   •   " +
                        done + " / " + CampaignCatalog.StageCount;'''),
    )
    for old, new in replacements:
        if old in text:
            text = text.replace(old, new, 1)
    if "II  ТУМАННЫЙ УЗЕЛ" not in text:
        raise SystemExit("ApplyTzGridCampaign: chapter II-V titles were not installed on the world map")
    if "unlocked >= 12" not in text or "unlocked >= 18" not in text or "unlocked >= 23" not in text:
        raise SystemExit("ApplyTzGridCampaign: chapter III-V unlock thresholds are missing")
    return text


if not PROJECT.is_dir():
    raise SystemExit("ApplyTzGridCampaign: disposable Unity copy is missing")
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
finish = """        private void OnGridStageFinished(bool won)
        {
            battleStarted = false;
            battleOver = false;
            if (pauseButton != null) pauseButton.gameObject.SetActive(false);
            if (continueButton != null) continueButton.gameObject.SetActive(false);
            if (won) selectedStageNumber = CampaignProgress.HighestUnlockedStage;
            currentStage = CampaignCatalog.GetStage(selectedStageNumber);
            ShowStageSelection();
        }
"""
if "private void OnGridStageFinished(" not in battle:
    battle = replace_once(
        battle,
        "        private void BeginStageCombat()",
        finish + "\n        private void BeginStageCombat()",
        "grid finish callback",
    )
else:
    start = battle.find("        private void OnGridStageFinished(")
    end = battle.find("        private void BeginStageCombat()", start)
    if start < 0 or end < 0:
        raise SystemExit("ApplyTzGridCampaign: grid finish callback cannot be replaced")
    battle = battle[:start] + finish + "\n" + battle[end:]
BATTLE.write_text(battle, encoding="utf-8")
battle = BATTLE.read_text(encoding="utf-8")
if "GlikaGridCampaign.IsGridStage" not in battle or "BuildCombatants();" not in battle:
    raise SystemExit("ApplyTzGridCampaign: chapter I Echo combat or grid hook is missing")
if "ShowStageSelection();" not in battle[battle.find("private void OnGridStageFinished("):battle.find("private void BeginStageCombat()")]:
    raise SystemExit("ApplyTzGridCampaign: grid finish does not return to stage select")
STAGE_DEF.write_text(STAGE_DEF_CS, encoding="utf-8")
PROGRESS.write_text(patch_progress(PROGRESS.read_text(encoding="utf-8")), encoding="utf-8")
if UI_PATCH.is_file():
    UI_PATCH.write_text(patch_ui(UI_PATCH.read_text(encoding="utf-8")), encoding="utf-8")
if UI.is_file():
    UI.write_text(patch_ui(UI.read_text(encoding="utf-8")), encoding="utf-8")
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
    if 'FindScene("GLIKA_TzGridCampaign"' not in story:
        if old not in story:
            raise SystemExit("ApplyTzGridCampaign: story presenter anchor missing")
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
    story = STORY.read_text(encoding="utf-8")
    if 'FindScene("GLIKA_StoryChapter01"' not in story or 'FindScene("GLIKA_TzGridCampaign"' not in story:
        raise SystemExit("ApplyTzGridCampaign: chapter II-V dialogues are not wired through GlikaStoryPresenter")
    if "GLIKA_STORY_SEEN_" not in story or "oncePerStage" not in story:
        raise SystemExit("ApplyTzGridCampaign: one-time story flag is missing")
print("Installed TZ chapter II-V catalog, unlocks, credits, cores and dialogues.")
