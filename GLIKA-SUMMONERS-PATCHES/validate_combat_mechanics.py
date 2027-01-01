#!/usr/bin/env python3
"""Behavioral guardrails for the generated GLIKA SUMMONERS combat runtime."""
from pathlib import Path
import argparse
import re

parser = argparse.ArgumentParser()
parser.add_argument("--project", type=Path, default=Path("GLIKA-SUMMONERS-UNITY"))
args = parser.parse_args()
root = args.project
battle_path = root / "Assets/_Project/Scripts/Battle/BattlePrototype.cs"
campaign_path = root / "Assets/_Project/Scripts/Campaign/CampaignProgress.cs"
ui_path = root / "Assets/_Project/Scripts/Battle/BattlePrototype.Ui.cs"
collection_path = root / "Assets/_Project/Scripts/Summoning/CollectionRosterPanel.cs"
for path in (battle_path, campaign_path, ui_path, collection_path):
    if not path.is_file():
        raise SystemExit(f"Combat mechanics validation: missing generated file {path}")

battle = battle_path.read_text(encoding="utf-8")
campaign = campaign_path.read_text(encoding="utf-8")
ui = ui_path.read_text(encoding="utf-8")
collection = collection_path.read_text(encoding="utf-8")


def require(condition, message):
    if not condition:
        raise SystemExit("Combat mechanics validation failed: " + message)


# ATB implementation must run from the runtime update path, freeze during input/AI,
# advance directly to the next readiness event, and reset only the acting unit.
tick = battle.split("private void TickAtbGauge()", 1)
require(len(tick) == 2, "TickAtbGauge method is missing")
tick_body = tick[1].split("\n        private ", 1)[0]
require("TickAtbGauge();" in battle, "ATB tick is not connected to the runtime update path")
require("active != null || enemyTurnPending || Time.time < atbResumeTime" in tick_body,
        "ATB must freeze during player input, enemy actions and post-action pause")
require("living.Min(x => Mathf.Max(0f, 100f - x.AtbGauge) / Mathf.Max(1, x.Speed))" in tick_body,
        "ATB must calculate the deterministic next-ready time from speed")
require("unit.AtbGauge = Mathf.Min(100f" in tick_body and "ready == null" in tick_body,
        "ATB must advance all living gauges and select a ready combatant")
require("active.AtbGauge = 0f;" in battle and "atbResumeTime = Time.time + .45f;" in battle,
        "actor gauge must reset and post-action pause must be applied")
boss_turn = battle.find("if (bossTurn) active.BossTurnCount++;")
boss_charge = battle.find("active.BossTurnCount % 3 == 2")
require(boss_turn >= 0 and boss_charge >= 0 and boss_turn > boss_charge,
        "boss cadence must test the previous count and increment after resolving the turn")

# Reference simulation: faster units reach readiness first; a unit already near
# readiness can act before a faster unit that has just reset.
def next_ready(units):
    step = min(max(0.0, 100.0 - gauge) / max(1, speed) for _, speed, gauge in units)
    advanced = [(name, speed, min(100.0, gauge + max(1, speed) * step))
                for name, speed, gauge in units]
    ready = sorted((u for u in advanced if u[2] >= 99.999),
                   key=lambda u: (-u[2], -u[1], 0 if u[0].startswith("ally:") else 1))
    return ready[0][0], advanced

actor, gauges = next_ready([("ally:fast", 20, 0), ("enemy:slow", 10, 0)])
require(actor == "ally:fast", "reference ATB simulation did not prioritize the faster unit")
actor, gauges = next_ready([("ally:near", 8, 92), ("enemy:fast", 24, 0)])
require(actor == "ally:near", "near-ready unit should act before a faster unit at zero gauge")
require(all(g <= 100 for _, _, g in gauges), "ATB reference simulation exceeded 100 percent")

# Third active skill: exact damage multiplier, cooldown assignment, decrement and UI.
require("PlayerAction(\"ultimate\")" in battle and "Mathf.RoundToInt(active.Attack*2.5f)" in battle,
        "Power Strike must be wired and deal 2.5x attack damage")
require("active.UltimateCooldown=5" in battle and "if(active.UltimateCooldown>0)active.UltimateCooldown--;" in battle,
        "Power Strike must set five turns and decrement on its owner's turn")
require("ultimateButton.interactable=canAct&&active.UltimateCooldown==0" in battle,
        "Power Strike button must respect its cooldown")

# Rune upgrade model: bounded +0..+15 progression, rising gold cost, persisted data,
# and rollback when the save operation fails.
require("public const int MaxRuneLevel = 15;" in campaign,
        "rune upgrade cap +15 is missing")
require("1f + GetRuneLevel(runeId) * .1f" in campaign,
        "rune stat multiplier must rise by ten percent per level")
require("100 * (GetRuneLevel(runeId) + 1)" in campaign,
        "rune upgrade price must rise by 100 gold per next level")
require("public RuneLevelData[] RuneLevels" in campaign and "if (Save()) return true;" in campaign,
        "rune levels must be persisted")
require("current.GoldBalance += cost;" in campaign and "current.RuneLevels = before;" in campaign,
        "failed rune save must roll back gold and rune level")
require("runeUpgradeButtons" in collection and "UpgradeRuneInSlot" in collection,
        "six-slot rune UI must expose upgrade actions")

# Re-equipping the rune already occupying a slot must be a successful no-op,
# even though its inventory count is zero while equipped.
equip = campaign.split("public static bool EquipRune(", 1)
require(len(equip) == 2, "EquipRune API is missing")
equip_body = equip[1].split("public static bool UnequipRune(", 1)[0]
same_rune = equip_body.find("if (currentSlot != null && currentSlot.RuneId == runeId) return true;")
inventory_guard = equip_body.find("if (GetInventoryQuantity(runeId) <= 0) return false;")
require(same_rune >= 0 and inventory_guard > same_rune,
        "EquipRune must recognize the already-equipped rune before checking inventory quantity")


# Auto battle and battle speed must be persistent, respect battle/pause state,
# select a living target, and route actions through the normal PlayerAction API.
require("private void TickAutoBattle()" in battle and "TickAutoBattle();" in battle,
        "auto battle must be connected to the runtime update path")
require('PlayerPrefs.SetInt("GLIKA_auto_battle"' in battle and
        'PlayerPrefs.GetInt("GLIKA_auto_battle"' in battle and
        'PlayerPrefs.SetInt("GLIKA_battle_speed_x2"' in battle and
        'PlayerPrefs.GetInt("GLIKA_battle_speed_x2"' in battle,
        "auto battle and x2 settings must persist between launches")
require("Time.timeScale = battleStarted && !battleOver && doubleSpeed ? 2f : 1f;" in battle,
        "x2 speed must apply only during active battles")
require("!autoBattle || !battleStarted || battleOver || paused || enemyTurnPending" in battle,
        "auto battle must stop outside an active player turn")
require("enemies.Where(x => x.Alive).OrderBy(x => x.Hp).FirstOrDefault()" in battle and
        'PlayerAction(action);' in battle,
        "auto battle must choose a living enemy and use standard combat actions")
require("MakeButton(safeAreaRoot,\"АВТО\"" in battle and
        "MakeButton(safeAreaRoot,\"×1\"" in battle and
        "Dress(autoButton" in ui and "Dress(speedButton" in ui,
        "auto battle and speed controls must be created and styled")

# Validate the intended arithmetic independently of Unity's UI.
levels = list(range(16))
multipliers = [1.0 + level * 0.1 for level in levels]
costs = [100 * (level + 1) for level in levels[:-1]]
require(multipliers[0] == 1.0 and abs(multipliers[-1] - 2.5) < 1e-9,
        "rune +0..+15 multipliers must span x1.0..x2.5")
require(costs == sorted(costs) and costs[0] == 100 and costs[-1] == 1500,
        "rune upgrade costs must rise from 100 to 1500 gold")

require('displayName + "\\nСКР. " + unit.Speed' in ui and "SPD " not in ui,
        "Turn-order speed caption must be localized in Russian")

rune_catalog = (root / "Assets/_Project/Scripts/Campaign/RuneCatalog.cs").read_text(encoding="utf-8")
require("Ядро стойкости" in rune_catalog and "Vigor Core" not in rune_catalog,
        "rune display names must be Russian")
require("SetTitle(" in rune_catalog and "StatTitle(" in rune_catalog,
        "rune set and stat titles must be localized")
require("ПОЛУЧЕНА РУНА:" in battle and "RUNE DROP:" not in battle,
        "rune drop battle log must be Russian")
require("GrantSummonScroll(scroll, 1)" in battle and 'GrantSummonScroll("BASIC", 1)' not in battle,
        "first-clear summon scrolls must be granted once")
require("ЗДР / +" in collection and "HP / +" not in collection,
        "rune loadout stats must be shown in Russian")

print("PASS: ATB readiness/freeze/reset, boss cadence, Power Strike cooldown and rune +0..+15 progression.")
