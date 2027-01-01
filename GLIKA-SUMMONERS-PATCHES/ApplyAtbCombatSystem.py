#!/usr/bin/env python3
"""Install a deterministic speed-based ATB turn scheduler into the disposable Unity copy."""
from pathlib import Path

ROOT = Path("GLIKA-SUMMONERS-UNITY/Assets/_Project/Scripts")
battle_path = ROOT / "Battle/BattlePrototype.cs"
ui_path = ROOT / "Battle/BattlePrototype.Ui.cs"
if not battle_path.is_file() or not ui_path.is_file():
    raise SystemExit("ATB patch requires the redesigned BattlePrototype runtime and UI.")

battle = battle_path.read_text(encoding="utf-8")


def replace_once(source, old, new, label):
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"ATB patch: expected exactly one anchor for {label}, found {count}")
    return source.replace(old, new, 1)


battle = replace_once(
    battle,
    "            public int Lane;\n            public bool Alive => Hp > 0;",
    "            public int Lane;\n            public float AtbGauge;\n            public int BossTurnCount;\n            public bool Alive => Hp > 0;",
    "ATB and per-boss turn counters",
)

start = battle.find("        private void StartRound()\n")
end = battle.find("        private void AdvanceTurn()", start)
if start < 0 or end < 0:
    raise SystemExit("ATB patch: StartRound/AdvanceTurn method boundaries not found")
old_start_round = battle[start:end]
guard_start = old_start_round.find("            if (allies.Count == 0 || enemies.Count == 0)")
guard_end = old_start_round.find("            turnQueue.Clear()", guard_start)
if guard_start < 0 or guard_end < 0:
    raise SystemExit("ATB patch: squad validation guard from ApplySummoningSystem is missing")
squad_guard = old_start_round[guard_start:guard_end]
new_start_round = """        // ATB: each living unit fills according to its speed.
        // Gauges are frozen while an action is being chosen.
        private void StartRound()
        {
""" + squad_guard + """            turnQueue.Clear();
            active = null;
        }

"""
battle = battle[:start] + new_start_round + battle[end:]

# The redesigned Update method owns both responsive layout and ATB ticking.
battle = replace_once(
    battle,
    "            UpdateUi();",
    "            TickAtbGauge();\n            UpdateUi();",
    "continuous ATB update hook",
)

tick_method = """        private float atbResumeTime;

        private void TickAtbGauge()
        {
            if (!battleStarted || battleOver || paused) return;

            var living = allies.Concat(enemies).Where(x => x.Alive).ToList();
            if (living.Count == 0) return;

            // Gauges stay frozen while a player chooses or an enemy action is running.
            if (active != null || enemyTurnPending || Time.time < atbResumeTime) return;

            // Resolve directly to the next ready unit; no real-time waiting is required.
            float step = living.Min(x => Mathf.Max(0f, 100f - x.AtbGauge) / Mathf.Max(1, x.Speed));
            foreach (var unit in living)
                unit.AtbGauge = Mathf.Min(100f, unit.AtbGauge + Mathf.Max(1, unit.Speed) * step);

            var ready = living
                .Where(x => x.AtbGauge >= 99.999f)
                .OrderByDescending(x => x.AtbGauge)
                .ThenByDescending(x => x.Speed)
                .ThenBy(x => x.IsAlly ? 0 : 1)
                .FirstOrDefault();
            if (ready == null) return;

            turnQueue.Clear();
            turnQueue.Add(ready);
            ready.Defending = false;
            round++;
            AdvanceTurn();
        }

"""
method_marker = "        private void AdvanceTurn()"
if battle.count(method_marker) != 1:
    raise SystemExit("ATB patch: AdvanceTurn method marker missing or duplicated")
battle = battle.replace(method_marker, tick_method + method_marker, 1)

battle = replace_once(
    battle,
    "        private void EndTurn(){ClearTargetSelection();if(turnQueue.Count>0)turnQueue.RemoveAt(0);AdvanceTurn();}",
    """        private void EndTurn()
        {
            ClearTargetSelection();
            if (active != null) active.AtbGauge = 0f;
            atbResumeTime = Time.time + .45f;
            turnQueue.Clear();
            AdvanceTurn();
        }""",
    "reset ATB after the actor completes or loses its turn",
)

battle = replace_once(
    battle,
    "            if (bossTurn) CheckBossPhase(active);",
    "            if (bossTurn) CheckBossPhase(active);",
    "check boss phase before resolving its turn",
)
battle = replace_once(
    battle,
    "            EndTurn();\n        }\n\n        private Combatant SelectEnemyTarget",
    "            if (bossTurn) active.BossTurnCount++;\n            EndTurn();\n        }\n\n        private Combatant SelectEnemyTarget",
    "count boss turns after resolving the current turn",
)
battle = replace_once(
    battle,
    "            else if (bossTurn && round > 0 && round % 3 == 2)",
    "            else if (bossTurn && active.BossTurnCount % 3 == 2)",
    "boss ability cadence independent of global ATB turns",
)

battle_path.write_text(battle, encoding="utf-8")

ui = ui_path.read_text(encoding="utf-8")
ui = replace_once(
    ui,
    """using System.Collections.Generic;
using UnityEngine;""",
    """using System.Collections.Generic;
using System.Linq;
using UnityEngine;""",
    "LINQ import for live ATB ordering",
)
ui = replace_once(ui, "private readonly Image[] turnOrderFrames = new Image[7];", "private readonly Image[] turnOrderFrames = new Image[10];", "all ten combatants in ATB queue")
ui = replace_once(ui, "private readonly RawImage[] turnOrderPictures = new RawImage[7];", "private readonly RawImage[] turnOrderPictures = new RawImage[10];", "ten ATB portraits")
ui = replace_once(ui, "private readonly Text[] turnOrderCaptions = new Text[7];", "private readonly Text[] turnOrderCaptions = new Text[10];", "ten ATB captions")
if "GlikaUi.Panel(root, 1100, 62, 900, 104" in ui:
    ui = replace_once(ui, "GlikaUi.Panel(root, 1100, 62, 900, 104", "GlikaUi.Panel(root, 860, 68, 1180, 118", "ten-unit ATB panel width")
ui = replace_once(ui, 'turnOrderTitle = Add(battleParts, GlikaUi.Label(root, "ПОРЯДОК ХОДОВ", 1100, 10, 900, 28, 18, Color.white));',
                  'turnOrderTitle = Add(battleParts, GlikaUi.Label(root, "ПОРЯДОК ХОДОВ", 860, 12, 1180, 28, 20, Color.white));',
                  "ATB title without green plaque")
ui = replace_once(ui, "float x = 670 + i * 124;", "float x = 292 + i * 112;", "compact ten-unit ATB positions")
ui = replace_once(ui, "GlikaUi.Panel(root, x, 76, 116, 72", "GlikaUi.Panel(root, x, 78, 104, 96", "compact ATB cards")
ui = replace_once(ui, "GlikaUi.Picture(root, null, x, 65, 48, 48)", "GlikaUi.Picture(root, null, x, 62, 56, 56)", "compact ATB portraits")
ui = replace_once(
    ui,
    "        private readonly Text[] turnOrderCaptions = new Text[10];",
    "        private readonly Text[] turnOrderCaptions = new Text[10];\n        private readonly Image[] turnOrderGaugeFills = new Image[10];",
    "ATB gauge UI fields",
)
ui = replace_once(
    ui,
    'turnOrderTitle = Add(battleParts, GlikaUi.Label(root, "ПОРЯДОК ХОДОВ", 860, 12, 1180, 28, 20, Color.white));',
    'turnOrderTitle = Add(battleParts, GlikaUi.Label(root, "ШКАЛА ХОДОВ • ПОРЯДОК", 860, 12, 1180, 28, 20, Color.white));',
    "ATB title",
)
ui = replace_once(
    ui,
    """                turnOrderCaptions[i] = Add(battleParts, GlikaUi.Label(root, "", x + 24, 112, 108, 24, 15, Color.white));
            }""",
    """                turnOrderCaptions[i] = Add(battleParts, GlikaUi.Label(root, "", x + 18, 112, 96, 40, 13, Color.white));
                turnOrderGaugeFills[i] = Add(battleParts, GlikaUi.Panel(root, x, 148, 88, 8, GlikaUi.Gold, GlikaUi.Line, 1));
                turnOrderGaugeFills[i].type = Image.Type.Filled;
                turnOrderGaugeFills[i].fillMethod = Image.FillMethod.Horizontal;
                turnOrderGaugeFills[i].fillOrigin = (int)Image.OriginHorizontal.Left;
                turnOrderGaugeFills[i].fillAmount = 0f;
            }""",
    "ATB bar construction",
)
ui = replace_once(
    ui,
    """            for (int i = 0; i < turnOrderFrames.Length; i++)
            {
                Combatant unit = i < turnQueue.Count ? turnQueue[i] : null;
                bool visible = unit != null && unit.Alive;
                turnOrderFrames[i].gameObject.SetActive(visible);
                turnOrderPictures[i].enabled = false;
                turnOrderCaptions[i].text = "";
                if (!visible) continue;

                string resourceName = unit.Name != null && unit.Name.StartsWith("GLK-", StringComparison.Ordinal)
                    ? SummonService.GetCreatureName(unit.Name) : unit.Name;
                string displayName = GlikaRussianLocalization.Translate(resourceName ?? unit.Name ?? "");
                if (displayName.Length > 10) displayName = displayName.Substring(0, 9) + "…";

                Texture2D portrait = Resources.Load<Texture2D>("Creatures/" + resourceName);
                turnOrderPictures[i].texture = portrait;
                turnOrderPictures[i].enabled = portrait != null;

                bool isActive = unit == active;
                Color edge = isActive ? GlikaUi.Gold : unit.IsAlly ? GlikaUi.Line : GlikaUi.Red;
                Color fill = isActive ? new Color32(72, 54, 12, 250) :
                    unit.IsAlly ? new Color32(16, 18, 22, 238) : new Color32(58, 18, 22, 238);
                turnOrderFrames[i].sprite = GlikaUi.Box(fill, edge, isActive ? 5 : 3);
                turnOrderFrames[i].color = Color.white;
                turnOrderCaptions[i].text = displayName + "\\nСКР. " + unit.Speed;
                turnOrderCaptions[i].color = isActive ? GlikaUi.GoldText : Color.white;
            }""",
    """            var ordered = allies.Concat(enemies).Where(x => x.Alive)
                .OrderByDescending(x => x == active)
                .ThenBy(x => Mathf.Max(0f, 100f - x.AtbGauge) / Mathf.Max(1, x.Speed))
                .ThenByDescending(x => x.Speed)
                .ThenBy(x => x.IsAlly ? 0 : 1)
                .Take(turnOrderFrames.Length)
                .ToList();

            for (int i = 0; i < turnOrderFrames.Length; i++)
            {
                Combatant unit = i < ordered.Count ? ordered[i] : null;
                bool visible = unit != null;
                turnOrderFrames[i].gameObject.SetActive(visible);
                turnOrderPictures[i].enabled = false;
                turnOrderCaptions[i].text = "";
                turnOrderGaugeFills[i].gameObject.SetActive(visible);
                if (!visible) continue;

                string resourceName = unit.Name != null && unit.Name.StartsWith("GLK-", StringComparison.Ordinal)
                    ? SummonService.GetCreatureName(unit.Name) : unit.Name;
                string displayName = GlikaRussianLocalization.Translate(resourceName ?? unit.Name ?? "");
                if (displayName.Length > 10) displayName = displayName.Substring(0, 9) + "…";

                Texture2D portrait = Resources.Load<Texture2D>("Creatures/" + resourceName);
                turnOrderPictures[i].texture = portrait;
                turnOrderPictures[i].enabled = portrait != null;

                bool isActive = unit == active;
                Color edge = isActive ? GlikaUi.Gold : unit.IsAlly ? GlikaUi.Line : GlikaUi.Red;
                Color fill = isActive ? new Color32(72, 54, 12, 250) :
                    unit.IsAlly ? new Color32(16, 18, 22, 238) : new Color32(58, 18, 22, 238);
                turnOrderFrames[i].sprite = GlikaUi.Box(fill, edge, isActive ? 5 : 3);
                turnOrderFrames[i].color = Color.white;
                turnOrderCaptions[i].text = displayName + "\\nСКР. " + unit.Speed + " • ATB " +
                    Mathf.RoundToInt(unit.AtbGauge) + "%";
                turnOrderCaptions[i].color = isActive ? GlikaUi.GoldText : Color.white;
                turnOrderGaugeFills[i].fillAmount = Mathf.Clamp01(unit.AtbGauge / 100f);
                turnOrderGaugeFills[i].color = isActive ? GlikaUi.GoldText :
                    unit.IsAlly ? GlikaUi.Bright : GlikaUi.Red;
            }""",
    "live ATB queue and gauge display",
)
ui = replace_once(
    ui,
    '"Раунд " + round + (active == null ? "" : "  •  ходит "',
    '"ХОД " + round + (active == null ? "" : "  •  ходит "',
    "ATB turn counter label",
)
ui_path.write_text(ui, encoding="utf-8")

# Fail fast if the final runtime/UI no longer expose the complete ATB path.
checks = {
    "combatants own an ATB gauge": "public float AtbGauge;" in battle,
    "combatants count their own boss turns": "public int BossTurnCount;" in battle,
    "speed-based ATB advances to next ready unit": "private void TickAtbGauge()" in battle and "Time.time < atbResumeTime" in battle and "living.Min(x => Mathf.Max(0f, 100f - x.AtbGauge) / Mathf.Max(1, x.Speed))" in battle,
    "actor gauge resets after action": "active.AtbGauge = 0f;" in battle and "active = null;" in battle,
    "boss charge cadence is per boss turn": "active.BossTurnCount % 3 == 2" in battle,
    "UI sorts by active actor and time to readiness": "OrderByDescending(x => x == active)" in ui and "100f - x.AtbGauge" in ui,
    "UI displays gauge percentage and a fill bar": '" • ATB "' in ui and "turnOrderGaugeFills[i].fillAmount" in ui,
}
failed = [name for name, ok in checks.items() if not ok]
if failed:
    raise SystemExit("ATB validation failed: " + ", ".join(failed))

print("Applied speed-based ATB scheduling, per-boss ability cadence and live ATB bars.")
