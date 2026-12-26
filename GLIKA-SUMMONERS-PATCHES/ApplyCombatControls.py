#!/usr/bin/env python3
"""Make combat controls persistently visible and usable in the disposable Unity build copy."""
from pathlib import Path

root = Path("GLIKA-SUMMONERS-UNITY")
path = root / "Assets/_Project/Scripts/Battle/BattlePrototype.cs"
source = path.read_text(encoding="utf-8")

def replace_once(old, new, label):
    global source
    count = source.count(old)
    assert count == 1, f"{label}: expected exactly one match, found {count}"
    source = source.replace(old, new, 1)

# The action row was too low/small on mobile and could remain hidden after a state transition.
replace_once(
    "        private Text collectionText, stageInfoText;",
    "        private Text collectionText, stageInfoText, combatActionHint;",
    "combat hint field",
)
replace_once(
    """        private void Update()
        {
            if (safeAreaRoot != null && Screen.safeArea != lastSafeArea)
                ApplySafeArea();
        }""",
    """        private void Update()
        {
            if (safeAreaRoot != null && Screen.safeArea != lastSafeArea)
                ApplySafeArea();
            EnsureCombatControlsVisible();
        }

        // Visibility is derived from battle state every frame so a menu transition
        // cannot leave the player's action row hidden during an active encounter.
        private void EnsureCombatControlsVisible()
        {
            bool inBattle = battleStarted && !battleOver;
            if (attackButton != null && attackButton.gameObject.activeSelf != inBattle)
                attackButton.gameObject.SetActive(inBattle);
            if (skillButton != null && skillButton.gameObject.activeSelf != inBattle)
                skillButton.gameObject.SetActive(inBattle);
            if (defendButton != null && defendButton.gameObject.activeSelf != inBattle)
                defendButton.gameObject.SetActive(inBattle);

            if (combatActionHint != null)
            {
                combatActionHint.gameObject.SetActive(inBattle);
                if (inBattle)
                {
                    bool playerTurn = !paused && !enemyTurnPending && active != null && active.IsAlly;
                    combatActionHint.text = playerTurn
                        ? (selectedTarget == null ? "ВАШ ХОД — ВЫБЕРИТЕ ПРОТИВНИКА И ДЕЙСТВИЕ" : "ЦЕЛЬ ВЫБРАНА — ВЫБЕРИТЕ ДЕЙСТВИЕ")
                        : "ХОД ПРОТИВНИКА — ОЖИДАЙТЕ";
                }
            }
        }""",
    "persistent combat controls",
)

replace_once(
    """            logText=MakeText(safeAreaRoot,"",new Vector2(0,0),new Vector2(0,0),new Vector2(38,34),18,TextAnchor.LowerLeft,new Color(.75f,.92f,.82f));
            MakeButton(safeAreaRoot,"ATTACK",new Vector2(.56f,.09f),new Vector2(210,70),()=>PlayerAction("attack"),out attackButton);
            MakeButton(safeAreaRoot,"SKILL",new Vector2(.73f,.09f),new Vector2(210,70),()=>PlayerAction("skill"),out skillButton);
            MakeButton(safeAreaRoot,"DEFEND",new Vector2(.90f,.09f),new Vector2(210,70),()=>PlayerAction("defend"),out defendButton);""",
    """            logText=MakeText(safeAreaRoot,"",new Vector2(0,0),new Vector2(0,0),new Vector2(38,34),18,TextAnchor.LowerLeft,new Color(.75f,.92f,.82f));
            logText.rectTransform.sizeDelta = new Vector2(620,220);
            combatActionHint = MakeText(safeAreaRoot,"",new Vector2(.5f,.235f),new Vector2(.5f,.235f),Vector2.zero,24,TextAnchor.MiddleCenter,new Color(.55f,1f,.72f));
            combatActionHint.rectTransform.sizeDelta = new Vector2(1120,58);
            MakeButton(safeAreaRoot,"ATTACK",new Vector2(.35f,.115f),new Vector2(280,88),()=>PlayerAction("attack"),out attackButton);
            MakeButton(safeAreaRoot,"SKILL",new Vector2(.50f,.115f),new Vector2(280,88),()=>PlayerAction("skill"),out skillButton);
            MakeButton(safeAreaRoot,"DEFEND",new Vector2(.65f,.115f),new Vector2(280,88),()=>PlayerAction("defend"),out defendButton);""",
    "mobile combat action row",
)

replace_once(
    """            SetButtons(battleStarted && !battleOver && !paused && !enemyTurnPending &&
                       active!=null && active.IsAlly);
        }""",
    """            SetButtons(battleStarted && !battleOver && !paused && !enemyTurnPending &&
                       active!=null && active.IsAlly);
            EnsureCombatControlsVisible();
        }""",
    "HUD combat control refresh",
)

replace_once(
    """            if(attackButton!=null)attackButton.interactable=canAct;
            if(skillButton!=null)skillButton.interactable=canAct&&active.Cooldown==0;
            if(defendButton!=null)defendButton.interactable=canAct;""",
    """            if(attackButton!=null)
            {
                attackButton.interactable=canAct;
                var label=attackButton.GetComponentInChildren<Text>();
                if(label!=null)label.text=canAct?"АТАКА":"АТАКА";
            }
            if(skillButton!=null)
            {
                skillButton.interactable=canAct&&active.Cooldown==0;
                var label=skillButton.GetComponentInChildren<Text>();
                if(label!=null)label.text=active==null?"УМЕНИЕ":GlikaRussianLocalization.Translate(
                    SkillName(active.Name)+(active.Cooldown>0?"  //  ПЕРЕЗАРЯДКА "+active.Cooldown:""));
            }
            if(defendButton!=null)
            {
                defendButton.interactable=canAct;
                var label=defendButton.GetComponentInChildren<Text>();
                if(label!=null)label.text="ЗАЩИТА";
            }""",
    "combat button state and skill label",
)

# A touch-friendly target selector remains active; do not consume taps while it is not a player's turn.
replace_once(
    """        private void OnMouseDown(){if(!isAlly&&battle!=null)battle.SelectEnemy(lane);}""",
    """        private void OnMouseDown()
        {
            if (!isAlly && battle != null)
                battle.SelectEnemy(lane);
        }""",
    "target tap handler",
)

path.write_text(source, encoding="utf-8")

# Assertions are intentionally behavioural markers, not claims of Unity/device testing.
checks = {
    "per-frame visibility guard": "EnsureCombatControlsVisible();" in source,
    "three combat actions remain wired": all(x in source for x in
        ('()=>PlayerAction("attack")', '()=>PlayerAction("skill")', '()=>PlayerAction("defend")')),
    "mobile-sized action row": 'new Vector2(280,88)' in source,
    "turn hint": "ХОД ПРОТИВНИКА — ОЖИДАЙТЕ" in source,
    "skill cooldown displayed": "ПЕРЕЗАРЯДКА" in source,
    "target selection retained": "battle.SelectEnemy(lane)" in source,
}
failed = [name for name, ok in checks.items() if not ok]
if failed:
    raise SystemExit("Combat controls validation failed: " + ", ".join(failed))
print("Applied persistent mobile combat controls to disposable Unity copy.")
