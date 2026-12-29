#!/usr/bin/env python3
"""Make summoning reachable: scrolls were never awarded, so every summon button stayed disabled.

3 basic scrolls once, 1 per first stage clear, a rare one for a boss stage, a legendary one for the final.
Imported at the end of ApplyCreatureArt.py.
"""
from pathlib import Path

SCRIPTS = Path("GLIKA-SUMMONERS-UNITY/Assets/_Project/Scripts")


def edit(path, pairs):
    text = path.read_text(encoding="utf-8")
    for old, new in pairs:
        if text.count(old) != 1:
            raise SystemExit(f"SummonAccess: expected exactly one anchor {old!r} in {path.name}, found {text.count(old)}")
        text = text.replace(old, new, 1)
    path.write_text(text, encoding="utf-8")


edit(SCRIPTS / "Battle/BattlePrototype.cs", [
    ("""            WriteLog(startupMessage);
            ShowStageSelection();
""", """            if (PlayerPrefs.GetInt("GLIKA_starter_scrolls", 0) == 0 && CampaignProgress.GrantSummonScroll("BASIC", 3))
            {
                PlayerPrefs.SetInt("GLIKA_starter_scrolls", 1);
                PlayerPrefs.Save();
                startupMessage += "\\nПОДАРОК: 3 СВИТКА ПРИЗЫВА.";
            }
            WriteLog(startupMessage);
            ShowStageSelection();
"""),
    ("""                        if (firstClear)
                            WriteLog("FIRST CLEAR — \"""", """                        if (firstClear)
                        {
                            string scroll = currentStage.StageNumber == CampaignCatalog.StageCount ? "LEGENDARY" :
                                currentStage.IsBossStage ? "RARE" : "BASIC";
                            if (CampaignProgress.GrantSummonScroll(scroll, 1))
                                WriteLog("ПОЛУЧЕН СВИТОК ПРИЗЫВА: " + (scroll == "BASIC" ? "ОБЫЧНЫЙ" : scroll == "RARE" ? "РЕДКИЙ" : "ЛЕГЕНДАРНЫЙ") + ".");
                        }
                        if (firstClear)
                            WriteLog("FIRST CLEAR — \""""),
    ('"GUARDIAN CODEX",new Vector2(.50f,.49f)', '"ПРИЗЫВ И ГЕРОИ",new Vector2(.50f,.49f)'),
])

edit(SCRIPTS / "Summoning/CollectionRosterPanel.cs", [
    ('"BASIC", new Vector2(.69f,.94f), new Vector2(112,44)', '"ПРИЗЫВ", new Vector2(.67f,.94f), new Vector2(150,62)'),
    ('"RARE", new Vector2(.82f,.94f), new Vector2(112,44)', '"РЕДКИЙ", new Vector2(.80f,.94f), new Vector2(150,62)'),
    ('"LEGEND", new Vector2(.95f,.94f), new Vector2(112,44)', '"ЛЕГЕНДА", new Vector2(.93f,.94f), new Vector2(150,62)'),
    ('scrollsText.text = "B " + availableScrolls + "  R " + rareScrolls + "  L " + legendaryScrolls;',
     'scrollsText.text = "СВИТКИ: " + availableScrolls + " / " + rareScrolls + " / " + legendaryScrolls;'),
])
