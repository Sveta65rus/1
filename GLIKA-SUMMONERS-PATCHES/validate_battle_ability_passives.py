#!/usr/bin/env python3
"""Validate the generated battle/ability/passive integration in a disposable Unity copy."""
from pathlib import Path
import sys

ROOT = Path("GLIKA-SUMMONERS-UNITY/Assets/_Project/Scripts")
CREATURE = ROOT / "Creatures/CreatureDefinition.cs"
BATTLE = ROOT / "Battle/BattlePrototype.cs"
PATCH = Path("GLIKA-SUMMONERS-PATCHES/ApplyBattleAbilityPassiveIntegration.py")
CONTRACT = Path("GLIKA-SUMMONERS-PATCHES/Abilities/AbilityContract.cs")
RUNTIME = Path("GLIKA-SUMMONERS-PATCHES/Abilities/AbilityRuntime.cs")
MIGRATION = Path("GLIKA-SUMMONERS-PATCHES/migrate_ability_catalog.py")
ART = Path("GLIKA-SUMMONERS-PATCHES/ApplyCreatureArt.py")
errors = []

def require(ok, message):
    if not ok:
        errors.append(message)

for path in (CREATURE, BATTLE, PATCH, ART, CONTRACT, MIGRATION, RUNTIME):
    require(path.is_file(), "Missing required integration file: " + str(path))

creature = CREATURE.read_text(encoding="utf-8") if CREATURE.is_file() else ""
battle = BATTLE.read_text(encoding="utf-8") if BATTLE.is_file() else ""
patch = PATCH.read_text(encoding="utf-8") if PATCH.is_file() else ""
art = ART.read_text(encoding="utf-8") if ART.is_file() else ""
contract = CONTRACT.read_text(encoding="utf-8") if CONTRACT.is_file() else ""
migration = MIGRATION.read_text(encoding="utf-8") if MIGRATION.is_file() else ""
runtime = RUNTIME.read_text(encoding="utf-8") if RUNTIME.is_file() else ""

for marker in ("AbilityDefinition[] abilities", "PassiveDefinition[] passives",
               "AbilityDefinition[] Abilities", "PassiveDefinition[] Passives"):
    require(marker in creature, "CreatureDefinition missing serialized ability/passive contract: " + marker)

for marker in ("BattlePassiveContext", "passiveEventBus.Register(unit,passive,state)",
               "AbilityKind.Active", "caster.Definition.Abilities.FirstOrDefault",
               "AbilityState.AbilityId", "active.Definition.Abilities.Any",
               "configuredEnemyAbility", "ExecuteCatalogAbility(enemy,SelectEnemyTarget(enemy))",
               "int targetLimit=", "target.IsAlly==caster.IsAlly",
               "if(caster==null) return false;"):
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
require("public bool IsRelevant(PassiveTrigger trigger" in battle,
        "Passive trigger ownership filter is missing")
require("target.IsAlly!=caster.IsAlly" in battle and "target.IsAlly==caster.IsAlly" in battle,
        "Battle effects are not team-relative for enemy and ally passives")
require("DebuffAttackPenalty" in battle and "AbilityEffect.DebuffAttack" in battle,
        "Temporary attack debuff effect or expiry is missing")
require("effect != AbilityEffect.ApplyBurn" in contract and "effect != AbilityEffect.Freeze" in contract and "effect != AbilityEffect.Stun" in contract,
        "Legacy chain effects are not all supported by the active ability contract")
require("targetRule == AbilityTargetRule.EnemyAll" in contract and "targetRule == AbilityTargetRule.AllyAll" in contract,
        "Legacy chain effects are not all supported by the active ability contract")
require("int targetLimit = ability.TargetRule == AbilityTargetRule.EnemyAll" in runtime and "targets.Count > targetLimit" in runtime,
        "AbilityExecutor rejects valid all-target resolutions")
require('"maxTargets": 1' in migration,
        "Migrated chained abilities must use one primary target")
require("Summon effect is not implemented" in contract,
        "Unsupported summon effects are not rejected by the ability contract")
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
