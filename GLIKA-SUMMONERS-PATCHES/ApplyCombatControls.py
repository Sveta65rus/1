#!/usr/bin/env python3
"""Make combat controls persistently visible and reliably touch-selectable in the disposable Unity build copy."""
from pathlib import Path

root = Path("GLIKA-SUMMONERS-UNITY")
path = root / "Assets/_Project/Scripts/Battle/BattlePrototype.cs"
source = path.read_text(encoding="utf-8")


def replace_once(old, new, label):
    global source
    count = source.count(old)
    assert count == 1, f"{label}: expected exactly one match, found {count}"
    source = source.replace(old, new, 1)


replace_once(
    "using UnityEngine.UI;",
    "using UnityEngine.UI;\nusing UnityEngine.EventSystems;",
    "event-system namespace",
)
replace_once(
    "        private Text statusText, turnText, logText;",
    "        private Text statusText, turnText, logText, combatActionHint;",
    "combat action hint field",
)
replace_once(
    "        private Text statusText, turnText, logText, combatActionHint;",
    "        private Text statusText, turnText, logText, combatActionHint;\n        private float lastAcceptedUiClickTime = -1f;",
    "global UI click debounce state",
)
replace_once(
    "        private Button attackButton, skillButton, defendButton, continueButton;",
    "        private Button attackButton, skillButton, defendButton, targetButton, continueButton;",
    "target button field",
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

        // Derive action-row visibility from battle state so menu transitions cannot hide it.
        private void EnsureCombatControlsVisible()
        {
            bool inBattle = battleStarted && !battleOver;
            if (attackButton != null && attackButton.gameObject.activeSelf != inBattle)
                attackButton.gameObject.SetActive(inBattle);
            if (skillButton != null && skillButton.gameObject.activeSelf != inBattle)
                skillButton.gameObject.SetActive(inBattle);
            if (defendButton != null && defendButton.gameObject.activeSelf != inBattle)
                defendButton.gameObject.SetActive(inBattle);
            if (targetButton != null && targetButton.gameObject.activeSelf != inBattle)
                targetButton.gameObject.SetActive(inBattle);

            if (combatActionHint != null)
            {
                combatActionHint.gameObject.SetActive(inBattle);
                if (inBattle)
                {
                    bool playerTurn = !paused && !enemyTurnPending && active != null && active.IsAlly;
                    combatActionHint.text = playerTurn
                        ? (selectedTarget == null ? "ВАШ ХОД — ВЫБЕРИТЕ ЦЕЛЬ И ДЕЙСТВИЕ" : "ЦЕЛЬ ВЫБРАНА — ВЫБЕРИТЕ ДЕЙСТВИЕ")
                        : "ХОД ПРОТИВНИКА — ОЖИДАЙТЕ";
                }
            }
        }""",
    "persistent combat controls",
)

replace_once(
    "            var camera=go.GetComponent<Camera>()??go.AddComponent<Camera>();",
    """            var camera=go.GetComponent<Camera>()??go.AddComponent<Camera>();
            if (go.GetComponent<PhysicsRaycaster>() == null)
                go.AddComponent<PhysicsRaycaster>();""",
    "world-space touch raycaster",
)
replace_once(
    "            var es=new GameObject(\"EventSystem\");es.AddComponent<UnityEngine.EventSystems.EventSystem>();\n            es.AddComponent<UnityEngine.EventSystems.StandaloneInputModule>();",
    """            var es = FindObjectOfType<UnityEngine.EventSystems.EventSystem>();
            if (es == null)
            {
                var esObject = new GameObject("EventSystem");
                es = esObject.AddComponent<UnityEngine.EventSystems.EventSystem>();
            }
            if (es.GetComponent<UnityEngine.EventSystems.StandaloneInputModule>() == null)
                es.gameObject.AddComponent<UnityEngine.EventSystems.StandaloneInputModule>();""",
    "single event system",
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
            MakeButton(safeAreaRoot,"АТАКА",new Vector2(.20f,.115f),new Vector2(280,88),()=>PlayerAction("attack"),out attackButton);
            MakeButton(safeAreaRoot,"УМЕНИЕ",new Vector2(.40f,.115f),new Vector2(280,88),()=>PlayerAction("skill"),out skillButton);
            MakeButton(safeAreaRoot,"ЗАЩИТА",new Vector2(.60f,.115f),new Vector2(280,88),()=>PlayerAction("defend"),out defendButton);
            MakeButton(safeAreaRoot,"ВЫБРАТЬ ЦЕЛЬ",new Vector2(.80f,.115f),new Vector2(280,88),SelectNextEnemy,out targetButton);""",
    "four-button mobile action row",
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
    """            if(attackButton!=null) attackButton.interactable=canAct;
            if(skillButton!=null) skillButton.interactable=canAct && active.Cooldown==0;
            if(defendButton!=null) defendButton.interactable=canAct;
            if(targetButton!=null)
            {
                targetButton.interactable=canAct && enemies.Any(x=>x.Alive);
                var targetLabel=targetButton.GetComponentInChildren<Text>();
                if(targetLabel!=null)
                    targetLabel.text=selectedTarget!=null && selectedTarget.Alive
                        ? "ЦЕЛЬ: "+GlikaRussianLocalization.Translate(selectedTarget.Name)
                        : "ВЫБРАТЬ ЦЕЛЬ";
            }""",
    "action and target button states",
)
replace_once(
    "        private void EnemyTurn()",
    """        private void SelectNextEnemy()
        {
            if (!battleStarted || battleOver || paused || enemyTurnPending || active == null || !active.IsAlly)
                return;
            var living = enemies.Where(x => x.Alive).OrderBy(x => x.Lane).ToList();
            if (living.Count == 0) return;
            int currentIndex = selectedTarget == null ? -1 : living.FindIndex(x => x == selectedTarget);
            SelectEnemy(living[(currentIndex + 1) % living.Count].Lane);
        }

        private void EnemyTurn()""",
    "cycle target action",
)

legacy_target_click = """        private void OnMouseDown(){if(!isAlly&&battle!=null)battle.SelectEnemy(lane);}"""
ally_target_click = """        private void OnMouseDown(){if(battle==null)return;if(isAlly)battle.SelectAlly(lane);else battle.SelectEnemy(lane);}"""
pointer_target_click = """        public void OnPointerClick(PointerEventData eventData)
        {
            SelectTarget();
        }

        private void OnMouseDown()
        {
            // Keep the legacy raycast as a fallback for desktop/editor play.
            SelectTarget();
        }

        private void SelectTarget()
        {
            if (battle == null) return;
            if (isAlly) battle.SelectAlly(lane);
            else battle.SelectEnemy(lane);
        }"""
if legacy_target_click in source:
    source = source.replace(legacy_target_click, pointer_target_click, 1)
elif ally_target_click in source:
    source = source.replace(ally_target_click, pointer_target_click, 1)
elif pointer_target_click not in source:
    raise SystemExit("pointer-based target selection: no known TargetClick implementation found")
replace_once(
    "    public sealed class TargetClick : MonoBehaviour",
    "    public sealed class TargetClick : MonoBehaviour, IPointerClickHandler",
    "pointer click interface",
)

replace_once(
    "button=go.AddComponent<Button>();button.targetGraphic=image;button.onClick.AddListener(()=>action());",
    """button=go.AddComponent<Button>();
            button.targetGraphic=image;
            button.onClick.AddListener(() =>
            {
                // Shared gate blocks accidental rapid taps across all runtime buttons.
                float now = Time.unscaledTime;
                if (now - lastAcceptedUiClickTime < 0.35f) return;
                lastAcceptedUiClickTime = now;
                action();
            });""",
    "global runtime button double-click protection",
)

path.write_text(source, encoding="utf-8")

checks = {
    "combat controls stay visible during battle": "EnsureCombatControlsVisible();" in source,
    "attack, skill and defend actions are wired": all(x in source for x in
        ('()=>PlayerAction("attack")', '()=>PlayerAction("skill")', '()=>PlayerAction("defend")')),
    "manual target cycle is wired": "SelectNextEnemy,out targetButton" in source and "private void SelectNextEnemy()" in source,
    "world touch raycaster is installed": "go.AddComponent<PhysicsRaycaster>()" in source,
    "pointer target selection is implemented": "IPointerClickHandler" in source and "OnPointerClick(PointerEventData eventData)" in source,
    "only one EventSystem is created": "FindObjectOfType<UnityEngine.EventSystems.EventSystem>()" in source,
    "skill cooldown is enforced": "active.Cooldown==0" in source,
    "all runtime buttons share a double-click debounce": "lastAcceptedUiClickTime" in source and "now - lastAcceptedUiClickTime < 0.35f" in source,
}
failed = [name for name, ok in checks.items() if not ok]
if failed:
    raise SystemExit("Combat input validation failed: " + ", ".join(failed))
print("Applied touch-safe combat input and target selection to disposable Unity copy.")
