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
    "private Button attackButton, skillButton, defendButton, targetButton, continueButton;",
    "private Button ultimateButton, attackButton, skillButton, defendButton, targetButton, continueButton;",
    "button field")
replace(battle_path,
    "if(active.BossControlCooldown>0)active.BossControlCooldown--;",
    "if(active.BossControlCooldown>0)active.BossControlCooldown--;\n            if(active.UltimateCooldown>0)active.UltimateCooldown--;",
    "cooldown decrement")
replace(battle_path,
    'MakeButton(safeAreaRoot,"УМЕНИЕ",new Vector2(.40f,.115f),new Vector2(280,88),()=>PlayerAction("skill"),out skillButton);',
    'MakeButton(safeAreaRoot,"УМЕНИЕ",new Vector2(.40f,.115f),new Vector2(280,88),()=>PlayerAction("skill"),out skillButton);\n            MakeButton(safeAreaRoot,"МОЩНЫЙ УДАР",new Vector2(.50f,.115f),new Vector2(280,88),()=>PlayerAction("ultimate"),out ultimateButton);',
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
    "            if(skillButton!=null) skillButton.interactable=canAct && active.Cooldown==0;",
    "            if(skillButton!=null) skillButton.interactable=canAct && active.Cooldown==0;\n            if(ultimateButton!=null){ultimateButton.interactable=canAct&&active.UltimateCooldown==0;var label=ultimateButton.GetComponentInChildren<Text>(true);if(label!=null)label.text=active!=null&&active.UltimateCooldown>0?\"МОЩНЫЙ УДАР // \"+active.UltimateCooldown:\"МОЩНЫЙ УДАР\";}",
    "button enabled state")
replace(battle_path,
    "            if (skillButton != null && skillButton.gameObject.activeSelf != inBattle)\n                skillButton.gameObject.SetActive(inBattle);",
    "            if (skillButton != null && skillButton.gameObject.activeSelf != inBattle)\n                skillButton.gameObject.SetActive(inBattle);\n            if (ultimateButton != null && ultimateButton.gameObject.activeSelf != inBattle)\n                ultimateButton.gameObject.SetActive(inBattle);",
    "persistent button visibility")

ui_text = ui_path.read_text(encoding="utf-8")
if 'Dress(ultimateButton, null, 1300, 748, 148, 148, 18,' not in ui_text:
    replace(ui_path,
        'Dress(attackButton, "АТАКА", 320, 822, 300, 80, 30,',
        'Dress(attackButton, "АТАКА", 256, 822, 250, 80, 26,',
        "attack layout")
    replace(ui_path,
        "Dress(skillButton, null, 640, 822, 300, 80, 22,",
        "Dress(skillButton, null, 512, 822, 250, 80, 20,",
        "skill layout")
    replace(ui_path,
        'Dress(ultimateButton, null, 960, 822, 300, 80, 22, GlikaUi.Violet, GlikaUi.Dark);\n            Dress(defendButton, "ЗАЩИТА", 1280, 822, 300, 80, 30, GlikaUi.Blue, GlikaUi.Dark);',
        'Dress(ultimateButton, null, 768, 822, 250, 80, 20, GlikaUi.Violet, GlikaUi.Dark);\n            Dress(defendButton, "ЗАЩИТА", 1024, 822, 250, 80, 26, GlikaUi.Blue, GlikaUi.Dark);',
        "ultimate and defend layout")
    replace(ui_path,
        "Dress(targetButton, null, 1600, 822, 300, 80, 22,",
        "Dress(targetButton, null, 1536, 822, 250, 80, 20,",
        "target layout")
print("Installed third active skill.")
