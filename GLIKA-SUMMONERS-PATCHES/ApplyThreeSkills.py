"""Install the third active combat action: a 2.5x power strike with a five-turn cooldown."""
from pathlib import Path

ROOT = Path("GLIKA-SUMMONERS-UNITY/Assets/_Project/Scripts")
battle_path = ROOT / "Battle/BattlePrototype.cs"
ui_path = ROOT / "Battle/BattlePrototype.Ui.cs"


def replace(path, old, new, label):
    text = path.read_text(encoding="utf-8")
    count = text.count(old)
    if count != 1:
        raise SystemExit(f"Three-skill patch: expected one anchor for {label}, found {count}")
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


replace(battle_path,
    "public int MaxHp, Hp, Attack, Defense, Speed, Cooldown, EnemySkillCooldown, BossControlCooldown, Shield, BurnTurns, BurnDamage, StunTurns, FreezeTurns;",
    "public int MaxHp, Hp, Attack, Defense, Speed, Cooldown, UltimateCooldown, EnemySkillCooldown, BossControlCooldown, Shield, BurnTurns, BurnDamage, StunTurns, FreezeTurns;",
    "combatant cooldown")
replace(battle_path,
    "private Button attackButton, skillButton, defendButton, continueButton;",
    "private Button ultimateButton, attackButton, skillButton, defendButton, continueButton;",
    "button field")
replace(battle_path,
    "if(active.BossControlCooldown>0)active.BossControlCooldown--;",
    "if(active.BossControlCooldown>0)active.BossControlCooldown--;\n            if(active.UltimateCooldown>0)active.UltimateCooldown--;",
    "cooldown decrement")
replace(battle_path,
    'MakeButton(safeAreaRoot,"SKILL",new Vector2(.73f,.09f),new Vector2(210,70),()=>PlayerAction("skill"),out skillButton);',
    'MakeButton(safeAreaRoot,"SKILL",new Vector2(.73f,.09f),new Vector2(210,70),()=>PlayerAction("skill"),out skillButton);\n            MakeButton(safeAreaRoot,"МОЩНЫЙ УДАР",new Vector2(.50f,.09f),new Vector2(210,70),()=>PlayerAction("ultimate"),out ultimateButton);',
    "button creation")
replace(battle_path,
    'if(action!="attack"&&action!="skill"&&action!="defend")return;',
    'if(action!="attack"&&action!="skill"&&action!="defend"&&action!="ultimate")return;\n            if(action=="ultimate"&&active.UltimateCooldown>0){WriteLog("Мощный удар перезаряжается: "+active.UltimateCooldown+" ходов.");RefreshHud();return;}',
    "action validation")
replace(battle_path,
    'if (action == "attack" && (target == null || target.IsAlly))',
    'if ((action == "attack" || action == "ultimate") && (target == null || target.IsAlly))',
    "enemy target fallback")
replace(battle_path,
    'else if(action=="attack"&&target!=null)DealDamage(active,target,active.Attack,"attacks");',
    'else if(action=="attack"&&target!=null)DealDamage(active,target,active.Attack,"attacks");\n            else if(action=="ultimate"&&target!=null&&!target.IsAlly){DealDamage(active,target,Mathf.RoundToInt(active.Attack*2.5f),"crushes");active.UltimateCooldown=5;}',
    "power strike damage")
replace(battle_path,
    "if(defendButton!=null)defendButton.interactable=canAct;",
    'if(defendButton!=null)defendButton.interactable=canAct;\n            if(ultimateButton!=null){ultimateButton.interactable=canAct&&active.UltimateCooldown==0;var label=ultimateButton.GetComponentInChildren<Text>(true);if(label!=null)label.text=active!=null&&active.UltimateCooldown>0?"МОЩНЫЙ УДАР // "+active.UltimateCooldown:"МОЩНЫЙ УДАР";}',
    "button enabled state")

replace(ui_path,
    'Dress(attackButton, "АТАКА", 370, 822, 390, 80, 34,',
    'Dress(attackButton, "АТАКА", 320, 822, 300, 80, 30,',
    "attack layout")
replace(ui_path,
    "Dress(skillButton, null, 770, 822, 390, 80, 28,",
    "Dress(skillButton, null, 640, 822, 300, 80, 22,",
    "skill layout")
replace(ui_path,
    'Dress(defendButton, "ЗАЩИТА", 1170, 822, 390, 80, 34, GlikaUi.Blue, GlikaUi.Dark);',
    'Dress(ultimateButton, null, 960, 822, 300, 80, 22, GlikaUi.Violet, GlikaUi.Dark);\n            Dress(defendButton, "ЗАЩИТА", 1280, 822, 300, 80, 30, GlikaUi.Blue, GlikaUi.Dark);',
    "ultimate layout")
replace(ui_path,
    "Dress(targetButton, null, 1550, 822, 390, 80, 28,",
    "Dress(targetButton, null, 1600, 822, 300, 80, 22,",
    "target layout")
print("Installed third active skill.")
