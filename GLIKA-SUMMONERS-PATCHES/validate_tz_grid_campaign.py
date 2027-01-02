#!/usr/bin/env python3
"""Check chapter II-V TZ data and disposable runtime hooks."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "Data" / "TzGridCampaign.v1.json"
ERRORS: list[str] = []


def require(condition: bool, message: str) -> None:
    if not condition:
        ERRORS.append(message)


catalog = json.loads(DATA.read_text(encoding="utf-8"))
require(catalog.get("playerHpBase") == 30, "Player HP base must be 30")
require(catalog.get("playerHpPerChapter") == 5, "Player HP must grow by 5 per chapter")
require(catalog.get("playerEnergyMax") == 6, "Player energy max must be 6")
require(catalog.get("playerEnergyPerTurn") == 1, "Player energy must restore 1 per turn")
require(catalog.get("basicAttack") == 4, "Basic attack must be 4")
up = {(row["from"], row["to"]): row for row in catalog.get("skillUpgrade") or []}
require(up.get((1, 2), {}).get("cores") == 1 and up.get((1, 2), {}).get("credits") == 50, "lv1-2 upgrade cost mismatch")
require(up.get((2, 3), {}).get("cores") == 2 and up.get((2, 3), {}).get("credits") == 120, "lv2-3 upgrade cost mismatch")
stages = {row["n"]: row for row in catalog.get("stages") or []}
require(stages[6]["credits"] == 80 and stages[6]["cores"] == 1, "Stage 6 reward mismatch")
require(len(stages[6]["enemies"]) == 2 and stages[6]["enemies"][0]["hp"] == 6, "Stage 6 drones mismatch")
require(stages[11]["enemies"][0]["hp"] == 40 and stages[11].get("unlockErase") is True, "Watcher boss mismatch")
require(len(stages[10]["wave0"]) == 3, "Ambush wave 1 must have 3 drones")
require(stages[17]["enemies"][0]["hp"] == 45, "Copy boss HP mismatch")
require(stages[22]["enemies"][0]["hp"] == 50, "Elder float HP mismatch")
require(stages[27]["enemies"][0]["hp"] == 60, "Architect HP mismatch")
require(stages[27]["credits"] == 500 and stages[27]["cores"] == 3, "Architect reward mismatch")
unity = ROOT.parent / "GLIKA-SUMMONERS-UNITY"
runtime = unity / "Assets/_Project/Scripts/Campaign/GlikaGridCampaign.cs"
catalog_cs = unity / "Assets/_Project/Scripts/Campaign/CampaignCatalog.cs"
if runtime.is_file():
    text = runtime.read_text(encoding="utf-8")
    require("playerHpBase" in text and "Сеть" in text and "Стирание" in text, "Grid runtime missing TZ skills")
if catalog_cs.is_file():
    text = catalog_cs.read_text(encoding="utf-8")
    require("StageCount = 28" in text, "Campaign catalog is not 28 stages")
    require("Вход в узел" in text and "Архитектор" in text, "Campaign catalog missing TZ stages")

if ERRORS:
    for error in ERRORS:
        print("FAIL: " + error)
    sys.exit(1)
print("PASS: TZ chapter II-V grid campaign data and hooks.")
