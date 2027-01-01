#!/usr/bin/env python3
"""Install TZ signature-effect hooks without inventing skill kits or balance numbers.

Hack is fully specified: for 1 turn the enemy skill is closed, basic action stays.
Rewrite / Glitch / Network / Erase stay as named hooks until the plan gives numbers
or an authored outcome list. No creature is assigned a new unique skill.
"""
from pathlib import Path

BATTLE = Path("GLIKA-SUMMONERS-UNITY/Assets/_Project/Scripts/Battle/BattlePrototype.cs")
LOCALIZATION = Path("GLIKA-SUMMONERS-UNITY/Assets/_Project/Scripts/UI/GlikaRussianLocalization.cs")


def replace_once(source: str, old: str, new: str, label: str) -> str:
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"SignatureEffects: expected exactly one {label}, found {count}")
    return source.replace(old, new, 1)


if not BATTLE.is_file():
    raise SystemExit("SignatureEffects: disposable BattlePrototype is missing")

battle = BATTLE.read_text(encoding="utf-8")
if "HackTurns" not in battle:
    if "UltimateCooldown" not in battle:
        raise SystemExit("SignatureEffects: wait until the three-skill patch is installed")
    battle = replace_once(
        battle,
        "StunTurns, FreezeTurns;",
        "StunTurns, FreezeTurns, HackTurns;",
        "combatant HackTurns field",
    )
    battle = replace_once(
        battle,
        'if(action=="skill"&&active.Cooldown>0)',
        'if((action=="skill"||action=="ultimate")&&active.HackTurns>0){WriteLog(active.Name+" не может применить умение: Взлом.");RefreshHud();return;}\n            if(action=="skill"&&active.Cooldown>0)',
        "player skill lock from Hack",
    )
    battle = replace_once(
        battle,
        "if (enemy == null || enemy.IsBoss || enemy.EnemySkillCooldown > 0) return false;",
        "if (enemy == null || enemy.IsBoss || enemy.EnemySkillCooldown > 0 || enemy.HackTurns > 0) return false;",
        "enemy skill lock from Hack",
    )
    battle = replace_once(
        battle,
        "            if(skillButton!=null) skillButton.interactable=canAct && active.Cooldown==0;",
        "            if(skillButton!=null) skillButton.interactable=canAct && active.Cooldown==0 && active.HackTurns==0;",
        "skill button Hack lock",
    )
    battle = replace_once(
        battle,
        "if(ultimateButton!=null){ultimateButton.interactable=canAct&&active.UltimateCooldown==0;",
        "if(ultimateButton!=null){ultimateButton.interactable=canAct&&active.UltimateCooldown==0&&active.HackTurns==0;",
        "ultimate button Hack lock",
    )
    battle = replace_once(
        battle,
        '            if (unit.StunTurns > 0) states.Add("STUN " + unit.StunTurns);',
        '            if (unit.StunTurns > 0) states.Add("STUN " + unit.StunTurns);\n            if (unit.HackTurns > 0) states.Add("HACK " + unit.HackTurns);',
        "Hack combat status",
    )
    battle = replace_once(
        battle,
        "            if (active != null) active.AtbGauge = 0f;",
        "            if (active != null) active.AtbGauge = 0f;\n            if (active != null && active.HackTurns > 0) active.HackTurns--;",
        "Hack duration tick",
    )
    battle = replace_once(
        battle,
        "cleanseTarget.StunTurns > 0 ||\n                                             cleanseTarget.FreezeTurns > 0;",
        "cleanseTarget.StunTurns > 0 ||\n                                             cleanseTarget.FreezeTurns > 0 ||\n                                             cleanseTarget.HackTurns > 0;",
        "cleanse sees Hack",
    )
    battle = replace_once(
        battle,
        "                    cleanseTarget.FreezeTurns = 0;",
        "                    cleanseTarget.FreezeTurns = 0;\n                    cleanseTarget.HackTurns = 0;",
        "cleanse clears Hack",
    )
    if "private void ApplyHack(" not in battle:
        battle = replace_once(
            battle,
            "        private void EndTurn()",
            """        private void ApplyHack(Combatant target)
        {
            if (target == null || !target.Alive) return;
            target.HackTurns = 1;
            WriteLog(target.Name + " получает Взлом: умение закрыто на 1 ход.");
        }

        private void ApplyRewriteDefense(Combatant target)
        {
            if (target == null || !target.Alive) return;
            WriteLog("Перезапись подготовлена: снижение защиты без новых чисел плана не применяется.");
        }

        private void ApplyRewriteAlly(Combatant target)
        {
            if (target == null || !target.Alive) return;
            WriteLog("Перезапись подготовлена: усиление союзника без новых чисел плана не применяется.");
        }

        private void ApplyGlitch(Combatant target)
        {
            if (target == null || !target.Alive) return;
            WriteLog("Глитч подготовлен: список заранее описанных эффектов в плане не задан.");
        }

        private void ApplyNetwork()
        {
            WriteLog("Сеть подготовлена: усиление отряда без новых чисел плана не применяется.");
        }

        private void ApplyErase(Combatant target)
        {
            if (target == null || !target.Alive) return;
            WriteLog("Стирание подготовлено: сила завершающего удара в плане не задана.");
        }

        private void EndTurn()""",
            "signature effect hooks",
        )
    BATTLE.write_text(battle, encoding="utf-8")

battle = BATTLE.read_text(encoding="utf-8")
if "private void ApplyHack(" in battle:
    replacements = (
        ('if(active.Name=="FROST")ApplyPlayerControl(target, true);',
         'if(active.Name=="FROST")ApplyHack(target);'),
        ('if(active.Name=="VOLT")ApplyPlayerControl(target, false);',
         'if(active.Name=="VOLT")ApplyHack(target);'),
        ("if(chained.Alive)ApplyPlayerControl(chained, false);",
         "if(chained.Alive)ApplyHack(chained);"),
        ("if (enemyTarget.Alive) ApplyPlayerControl(enemyTarget, true, Mathf.Max(1, skill.Duration));",
         "if (enemyTarget.Alive) ApplyHack(enemyTarget);"),
        ("if (enemyTarget.Alive) ApplyPlayerControl(enemyTarget, false, Mathf.Max(1, skill.Duration));",
         "if (enemyTarget.Alive) ApplyHack(enemyTarget);"),
        ("if (chained.Alive) ApplyPlayerControl(chained, false, Mathf.Max(1, skill.Duration));",
         "if (chained.Alive) ApplyHack(chained);"),
        ("else if(target.Alive && effect==AbilityEffect.Freeze) ApplyPlayerControl(target,true,duration);",
         "else if(target.Alive && effect==AbilityEffect.Freeze) ApplyHack(target);"),
        ("else if(target.Alive && effect==AbilityEffect.Stun) ApplyPlayerControl(target,false,duration);",
         "else if(target.Alive && effect==AbilityEffect.Stun) ApplyHack(target);"),
        ("if(chained.Alive && effect==AbilityEffect.Stun) ApplyPlayerControl(chained,false,duration);",
         "if(chained.Alive && effect==AbilityEffect.Stun) ApplyHack(chained);"),
        ("else if(chained.Alive && effect==AbilityEffect.Freeze) ApplyPlayerControl(chained,true,duration);",
         "else if(chained.Alive && effect==AbilityEffect.Freeze) ApplyHack(chained);"),
        ("ApplyPlayerControl(enemyTarget,true,durationTurns);",
         "ApplyHack(enemyTarget);"),
        ("ApplyPlayerControl(enemyTarget,false,durationTurns);",
         "ApplyHack(enemyTarget);"),
        ("if(chained.Alive) ApplyPlayerControl(chained,false,durationTurns);",
         "if(chained.Alive) ApplyHack(chained);"),
        ("                    if (target.FreezeTurns > 0) return false;\n                    target.FreezeTurns = 1;\n                    WriteLog(\"GLACIER uses FROST BIND: \" + target.Name + \" will lose its next turn.\");",
         "                    if (target.HackTurns > 0) return false;\n                    ApplyHack(target);"),
        ("                    if (target.StunTurns > 0) return false;\n                    target.StunTurns = 1;\n                    WriteLog(\"SPARK uses STATIC BURST: \" + target.Name + \" is stunned.\");",
         "                    if (target.HackTurns > 0) return false;\n                    ApplyHack(target);"),
        ("                    if (target.Alive) target.StunTurns = 1;",
         "                    if (target.Alive) ApplyHack(target);"),
        ("            if (bossTurn && active.BossAbilityPrimed)",
         "            if (bossTurn && active.HackTurns > 0)\n            {\n                var hackedTarget=SelectEnemyTarget(active);\n                if(hackedTarget!=null)DealDamage(active,hackedTarget,active.Attack,\"strikes\");\n            }\n            else if (bossTurn && active.BossAbilityPrimed)"),
        ("            string action = active.UltimateCooldown == 0 ? \"ultimate\"\n                : active.Cooldown == 0 && autoSkillFailed != active ? \"skill\" : \"attack\";",
         "            string action = active.HackTurns > 0 ? \"attack\"\n                : active.UltimateCooldown == 0 ? \"ultimate\"\n                : active.Cooldown == 0 && autoSkillFailed != active ? \"skill\" : \"attack\";"),
        ("                    bool hadNegative=target.BurnTurns>0 || target.StunTurns>0 || target.FreezeTurns>0;\n                    if(!hadNegative) return false;\n                    target.BurnTurns=0; target.BurnDamage=0; target.StunTurns=0; target.FreezeTurns=0;",
         "                    bool hadNegative=target.BurnTurns>0 || target.StunTurns>0 || target.FreezeTurns>0 || target.HackTurns>0;\n                    if(!hadNegative) return false;\n                    target.BurnTurns=0; target.BurnDamage=0; target.StunTurns=0; target.FreezeTurns=0; target.HackTurns=0;"),
        ("                bool hadNegative=allyTarget.BurnTurns>0 || allyTarget.StunTurns>0 || allyTarget.FreezeTurns>0;\n                if(!hadNegative){WriteLog(caster.SkillName+\" — \"+allyTarget.Name+\" has no negative effects.\");return false;}\n                allyTarget.BurnTurns=0; allyTarget.BurnDamage=0; allyTarget.StunTurns=0; allyTarget.FreezeTurns=0;",
         "                bool hadNegative=allyTarget.BurnTurns>0 || allyTarget.StunTurns>0 || allyTarget.FreezeTurns>0 || allyTarget.HackTurns>0;\n                if(!hadNegative){WriteLog(caster.SkillName+\" — \"+allyTarget.Name+\" has no negative effects.\");return false;}\n                allyTarget.BurnTurns=0; allyTarget.BurnDamage=0; allyTarget.StunTurns=0; allyTarget.FreezeTurns=0; allyTarget.HackTurns=0;"),
    )
    for old, new in replacements:
        if old in battle:
            battle = battle.replace(old, new)
    BATTLE.write_text(battle, encoding="utf-8")

if LOCALIZATION.is_file():
    localization = LOCALIZATION.read_text(encoding="utf-8")
    localization = localization.replace('["GLACIAL LOCK"]="ЗАМОРОЗКА"', '["GLACIAL LOCK"]="ВЗЛОМ"')
    localization = localization.replace('["Freeze"]="Заморозка"', '["Freeze"]="Взлом"')
    localization = localization.replace('["Stun"]="Оглушение"', '["Stun"]="Взлом"')
    localization = localization.replace('["Glass Comet"]="Заморозка"', '["Glass Comet"]="Взлом"')
    localization = localization.replace('["Night Circuit"]="Оглушение"', '["Night Circuit"]="Взлом"')
    if '{"HACK ", "ВЗЛОМ "}' not in localization and '{"FROZEN ", "ЗАМОРОЖЕН "}' in localization:
        localization = localization.replace(
            '{"FROZEN ", "ЗАМОРОЖЕН "}, {"STUN ", "ОГЛУШЁН "}, {"GUARD", "ЗАЩИТА"},',
            '{"FROZEN ", "ЗАМОРОЖЕН "}, {"STUN ", "ОГЛУШЁН "}, {"HACK ", "ВЗЛОМ "}, {"GUARD", "ЗАЩИТА"},',
            1,
        )
    LOCALIZATION.write_text(localization, encoding="utf-8")

print("Installed TZ signature-effect hooks. Player control skills now apply Hack for 1 turn. Other effects stay without invented numbers.")
