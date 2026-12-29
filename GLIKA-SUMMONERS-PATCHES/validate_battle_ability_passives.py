#!/usr/bin/env python3
"""Validate the generated battle/ability/passive integration in a disposable Unity copy."""
from pathlib import Path
import sys

ROOT = Path("GLIKA-SUMMONERS-UNITY/Assets/_Project/Scripts")
CREATURE = ROOT / "Creatures/CreatureDefinition.cs"
BATTLE = ROOT / "Battle/BattlePrototype.cs"
PATCH = Path("GLIKA-SUMMONERS-PATCHES/ApplyBattleAbilityPassiveIntegration.py")
ART = Path("GLIKA-SUMMONERS-PATCHES/ApplyCreatureArt.py")
errors = []

def require(ok, message):
    if not ok:
        errors.append(message)

for path in (CREATURE, BATTLE, PATCH, ART):
    require(path.is_file(), "Missing required integration file: " + str(path))

creature = CREATURE.read_text(encoding="utf-8") if CREATURE.is_file() else ""
battle = BATTLE.read_text(encoding="utf-8") if BATTLE.is_file() else ""
patch = PATCH.read_text(encoding="utf-8") if PATCH.is_file() else ""
art = ART.read_text(encoding="utf-8") if ART.is_file() else ""

for marker in ("AbilityDefinition[] abilities", "PassiveDefinition[] passives",
               "AbilityDefinition[] Abilities", "PassiveDefinition[] Passives"):
    require(marker in creature, "CreatureDefinition missing serialized ability/passive contract: " + marker)

for marker in ("BattlePassiveContext", "passiveEventBus.Register(unit,passive,state)",
               "AbilityKind.Active", "caster.Definition.Abilities.FirstOrDefault",
               "AbilityState.AbilityId"):
    require(marker in battle, "Generated battle runtime missing " + marker)

for marker in ("AbilityTargetRule.Self", "AbilityTargetRule.EnemySingle",
               "AbilityTargetRule.EnemyAll", "AbilityTargetRule.AllySingle",
               "AbilityTargetRule.AllyLowestHpRatio", "AbilityTargetRule.AllyAll",
               "AbilityTargetRule.SelfOrAlly", "AbilityTargetRule.AnySingle"):
    require(marker in battle, "Active target resolver missing " + marker)

for marker in ("PassiveTrigger.BattleStart", "PassiveTrigger.TurnStart",
               "PassiveTrigger.BeforeAttack", "PassiveTrigger.AfterAttack",
               "PassiveTrigger.BeforeDamage", "PassiveTrigger.AfterDamage",
               "PassiveTrigger.AfterHeal", "PassiveTrigger.AllyDeath",
               "PassiveTrigger.EnemyDeath", "PassiveTrigger.TurnEnd"):
    require(marker in battle, "Battle loop does not publish " + marker)

require("ApplyBattleAbilityPassiveIntegration.py" in art,
        "Final patch orchestration does not invoke battle ability/passive integration")
require("НЕ ТРОГАТЬ" not in patch,
        "Integration patch must never write to protected source")
require("dispatchingPassiveEffects" in battle,
        "Passive dispatch recursion guard is missing")
require("passiveBattleStartPublished=false; passiveEventBus.Clear();" in battle,
        "Passive registrations are not reset between battles")

if errors:
    for error in errors:
        print("FAIL: " + error)
    print("RESULT: FAIL (" + str(len(errors)) + " error(s))")
    sys.exit(1)

print("PASS: CreatureDefinition carries configured active abilities and passives.")
print("PASS: configured active ability selection and complete target-rule dispatch are generated.")
print("PASS: passive registrations and battle/turn/combat event publishing are wired.")
print("RESULT: PASS")
