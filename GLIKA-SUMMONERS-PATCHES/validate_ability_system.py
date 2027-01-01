#!/usr/bin/env python3
"""Static contract and legacy-migration checks for the GLIKA ability system."""
from __future__ import annotations
import json
import re
import sys
from pathlib import Path
from migrate_ability_catalog import migrate_catalog

ROOT = Path(__file__).resolve().parent
CATALOG = ROOT / "Data/CreatureCatalog.v1.json"
CONTRACT = ROOT / "Abilities/AbilityContract.cs"
EXECUTOR = ROOT / "Abilities/AbilityRuntime.cs"
PASSIVES = ROOT / "Abilities/PassiveEventBus.cs"
POLICIES = ROOT / "Abilities/PassiveRuntimePolicies.cs"
PASSIVE_INTEGRATION = ROOT / "ApplyPassiveBattleIntegration.py"
INSTALLER = ROOT / "ApplyAbilitySystem.py"
ART = ROOT / "ApplyCreatureArt.py"
WORKFLOW = ROOT.parent / ".github/workflows/glika-summoners-gameci.yml"

errors: list[str] = []
def require(ok: bool, message: str) -> None:
    if not ok: errors.append(message)
def read(path: Path) -> str:
    require(path.is_file(), "Missing file: " + str(path))
    return path.read_text(encoding="utf-8") if path.is_file() else ""

try:
    catalog = json.loads(read(CATALOG))
except json.JSONDecodeError as exc:
    errors.append("CreatureCatalog.v1.json is invalid: " + str(exc))
    catalog = {}

contract, executor, passives, policies, installer, art, workflow, passive_integration = map(
    read, (CONTRACT, EXECUTOR, PASSIVES, POLICIES, INSTALLER, ART, WORKFLOW, PASSIVE_INTEGRATION)
)

creatures = catalog.get("creatures", [])
require(len(creatures) == 30, f"Expected 30 existing catalog records, found {len(creatures)}")
try:
    migrated = migrate_catalog(catalog)
    migrated_creatures = migrated.get("creatures", [])
    require(migrated.get("schemaVersion") == 2, "Migrated catalog schemaVersion must be 2")
    require(len(migrated_creatures) == len(creatures), "Migration changed creature count")
    for item in migrated_creatures:
        abilities = item.get("abilities", [])
        require(len(abilities) == 1, f"{item.get('id')}: legacy migration must create exactly one active ability")
        source_item = next((x for x in creatures if x.get("id") == item.get("id")), None)
        source_passives = (source_item or {}).get("passives", []) or []
        require(item.get("passives") == source_passives,
                f"{item.get('id')}: migration must preserve authored passive definitions")
        require(item.get("signatureSkill") == next((x.get("signatureSkill") for x in creatures if x.get("id") == item.get("id")), None),
                f"{item.get('id')}: legacy signatureSkill must be preserved")
except (ValueError, KeyError, TypeError) as exc:
    errors.append("Catalog migration failed: " + str(exc))
# Exercise migration with an authored passive so the validator cannot regress to
# requiring empty arrays for every creature.
if creatures:
    probe = dict(catalog)
    probe["creatures"] = [dict(creatures[0], passives=[{
        "id": "VALIDATOR-PROBE-PASSIVE", "displayName": "Проверка",
        "trigger": "BattleStart", "effect": "Shield", "targetRule": "Self",
        "power": 0.1, "durationTurns": 0, "internalCooldownTurns": 1,
        "chance": 1.0, "maxActivationsPerBattle": 1
    }])]
    try:
        probe_result = migrate_catalog(probe)
        require(probe_result["creatures"][0].get("passives") == probe["creatures"][0]["passives"],
                "Migration must preserve a non-empty authored passive array")
    except (ValueError, KeyError, TypeError) as exc:
        errors.append("Synthetic passive migration failed: " + str(exc))

ids: set[str] = set()
skill_ids: set[str] = set()
passive_ids: set[str] = set()
effect_map = {
    "Damage": ("Damage", "EnemySingle"),
    "Heal": ("Heal", "AllyLowestHpRatio"),
    "Shield": ("Shield", "SelfOrAlly"),
    "Buff": ("BuffAttack", "SelfOrAlly"),
    "ApplyBurn": ("ApplyBurn", "EnemySingle"),
    "Freeze": ("Freeze", "EnemySingle"),
    "Stun": ("Stun", "EnemySingle"),
    "Cleanse": ("Cleanse", "SelfOrAlly"),
}
for item in creatures:
    cid = item.get("id")
    skill = item.get("signatureSkill") or {}
    require(isinstance(cid, str) and cid and cid not in ids, f"Duplicate/empty creature ID: {cid}")
    ids.add(cid)
    sid = skill.get("id")
    require(isinstance(sid, str) and sid and sid not in skill_ids, f"{cid}: duplicate/empty skill ID")
    skill_ids.add(sid)
    effect = skill.get("effect")
    require(effect in effect_map, f"{cid}: unmapped legacy effect {effect!r}")
    if effect in effect_map:
        expected_effect, expected_target = effect_map[effect]
        require(skill.get("targetRule") == expected_target,
                f"{cid}: legacy target mismatch for {effect}")
        require(expected_effect in contract, f"{cid}: migration target {expected_effect} absent from contract")
    require("FromLegacySignatureSkill" in contract, "Legacy migration adapter is missing")
require("TryCreateFromCatalog" in contract and "Enum.TryParse<PassiveTrigger>" in contract,
        "Passive catalog factory must parse named trigger/effect/target enums")
require("passive effect is not implemented by the battle adapter" in contract,
        "Passive factory must fail closed for unsupported effects")
for creature in creatures:
    passive_items = creature.get("passives", [])
    require(isinstance(passive_items, list), f"{creature.get('id')}: passives must be an array")
    for passive in passive_items:
        require(isinstance(passive, dict), f"{creature.get('id')}: passive entry must be an object")
        if not isinstance(passive, dict):
            continue
        passive_id = passive.get("id")
        require(isinstance(passive_id, str) and passive_id and passive_id not in passive_ids,
                f"{creature.get('id')}: duplicate or empty passive ID {passive_id!r}")
        if isinstance(passive_id, str):
            passive_ids.add(passive_id)
        for field in ("id", "displayName", "trigger", "effect", "targetRule"):
            require(isinstance(passive.get(field), str) and passive.get(field),
                    f"{creature.get('id')}: passive is missing string field {field}")
        trigger = passive.get("trigger")
        effect = passive.get("effect")
        target = passive.get("targetRule")
        require(trigger in {"BattleStart", "TurnStart", "BeforeAttack", "AfterAttack",
                            "BeforeDamage", "AfterDamage", "AfterHeal", "AllyDeath",
                            "EnemyDeath", "TurnEnd"},
                f"{creature.get('id')}/{passive_id}: unsupported trigger {trigger!r}")
        allowed = {
            "Damage": {"EnemySingle"}, "ApplyBurn": {"EnemySingle"},
            "Freeze": {"EnemySingle"}, "Stun": {"EnemySingle"},
            "Heal": {"Self", "AllySingle", "AllyLowestHpRatio", "SelfOrAlly"},
            "Shield": {"Self", "AllySingle", "AllyLowestHpRatio", "SelfOrAlly"},
            "BuffAttack": {"Self", "AllySingle", "AllyLowestHpRatio", "SelfOrAlly"},
            "Cleanse": {"Self", "AllySingle", "AllyLowestHpRatio", "SelfOrAlly"},
        }
        require(effect in allowed and target in allowed.get(effect, set()),
                f"{creature.get('id')}/{passive_id}: unsupported effect/target pair {effect!r}/{target!r}")
        numeric_rules = {
            "power": (int, float, 0, None),
            "durationTurns": (int, 0, 0, None),
            "internalCooldownTurns": (int, 0, 0, None),
            "chance": (int, float, 0, 1),
            "maxActivationsPerBattle": (int, 0, 0, None),
        }
        for field, (kind, _unused, minimum, maximum) in numeric_rules.items():
            value = passive.get(field, {"power": 1.0, "durationTurns": 0,
                "internalCooldownTurns": 0, "chance": 1.0,
                "maxActivationsPerBattle": 0}[field])
            valid_type = isinstance(value, kind) and not isinstance(value, bool)
            require(valid_type and value >= minimum and (maximum is None or value <= maximum),
                    f"{creature.get('id')}/{passive_id}: invalid {field}={value!r}")
        if effect in {"ApplyBurn", "Freeze", "Stun", "BuffAttack"}:
            require(passive.get("durationTurns", 0) >= 1,
                    f"{creature.get('id')}/{passive_id}: timed effect requires durationTurns >= 1")

for marker in (
    "AbilityKind", "AbilityTargetRule", "AbilityEffect", "AbilityResource",
    "resourceCost", "cooldownTurns", "durationTurns", "maxTargets",
    "FromLegacySignatureSkill", "IsValid"
):
    require(marker in contract, "Ability contract missing " + marker)
for marker in (
    "AbilityExecutor", "TryExecute", "TryResolveTargets", "TryReserve",
    "CommitReservation", "CancelReservation", "StartCooldown", "MarkActivated",
    "chainToNextTarget", "chainPowerRatio", "RuntimeState.AbilityId",
    "targets.Count > ability.MaxTargets"
):
    require(marker in executor, "Active executor missing " + marker)
for marker in (
    "PassiveTrigger", "PassiveEventBus", "Register", "Publish",
    "InternalCooldownTurns", "MaxActivationsPerBattle", "Chance",
    "ReferenceEquals(owner, other.owner)", "state.PassiveId, definition.Id",
    "CanTrigger(PassiveDefinition passive, object owner, PassiveEvent passiveEvent)",
    "context.CanTrigger(item.Definition, item.Owner, passiveEvent)",
    "TryApply(PassiveDefinition passive, object owner, PassiveEvent passiveEvent)",
    "item.Definition.Chance <= 0f || randomValue() > item.Definition.Chance"
):
    require(marker in contract + passives, "Passive event system missing " + marker)
require("BattleAbilityContext" in read(ROOT / "ApplySummoningSystem.py"), "Battle adapter is not generated")
require("ExecuteCatalogAbility(active, target)" in read(ROOT / "ApplySummoningSystem.py"), "Catalog skills are not dispatched through AbilityExecutor")
require("public CreatureDefinition Definition;" in read(ROOT / "ApplySummoningSystem.py"), "Combatant does not retain CreatureDefinition")
require("Definition=spec.Definition" in read(ROOT / "ApplySummoningSystem.py"), "CreatureDefinition is not copied from CreatureSpec to Combatant")
require("definitionById.TryGetValue(instance.CreatureId, out var creatureDefinition)" in read(ROOT / "ApplySummoningSystem.py"), "Collection roster does not resolve CreatureDefinition by creature ID")
require("instance.InstanceId, creatureDefinition)" in read(ROOT / "ApplySummoningSystem.py"), "Collection CreatureSpec does not receive its CreatureDefinition")
require("AbilityState.TickTurn()" in read(ROOT / "ApplySummoningSystem.py"), "Ability runtime cooldown is not ticked with battle turns")
require('effect=="cleanse"' in read(ROOT / "ApplySummoningSystem.py"), "Catalog adapter does not support Cleanse")
require("ApplyAbilityEffect(caster,target,effect,power,secondaryPower,durationTurns,chainToNextTarget,chainPowerRatio)" in read(ROOT / "ApplySummoningSystem.py"), "Battle adapter does not dispatch the AbilityDefinition effect parameters")
require("owner.ApplyCatalogSignatureSkill(caster,target)" not in read(ROOT / "ApplySummoningSystem.py"), "AbilityExecutor still delegates to the legacy effect handler")
require("AbilityEffect.BuffAttack" in read(ROOT / "ApplySummoningSystem.py"), "Battle adapter is missing direct BuffAttack effect handling")
for marker in (
    "case AbilityEffect.Damage:", "case AbilityEffect.Heal:", "case AbilityEffect.Shield:",
    "case AbilityEffect.BuffAttack:", "case AbilityEffect.Cleanse:",
    "case AbilityEffect.ApplyBurn:", "case AbilityEffect.Freeze:", "case AbilityEffect.Stun:",
    "chainToNextTarget", "chainPowerRatio"
):
    require(marker in read(ROOT / "ApplySummoningSystem.py"), "Battle effect dispatcher missing " + marker)
require("if(chainToNextTarget && (effect==AbilityEffect.Damage || effect==AbilityEffect.Stun || effect==AbilityEffect.Freeze || effect==AbilityEffect.ApplyBurn))" in read(ROOT / "ApplySummoningSystem.py"), "Damage/status chain dispatch is missing")
require("SpawnImpact(visuals[target].transform.position,new Color(.3f,1f,.48f))" in read(ROOT / "ApplySummoningSystem.py"), "Heal impact feedback is missing")
require("ApplyPlayerControl(chained,false,duration)" in read(ROOT / "ApplySummoningSystem.py"), "Chained stun is missing")
campaign_patch = read(ROOT / "ApplySummoningSystem.py")
require('creature_whitelist_check = "!validCreatures.Contains(entry.CreatureId)"' in campaign_patch, "Campaign save normalization patch is missing")
require('campaign = campaign.replace(creature_whitelist_check, "!IsKnownCreature(entry.CreatureId)")' in campaign_patch, "Campaign save normalization does not validate dynamic creature IDs")
require('campaign.count(creature_whitelist_check) != 3' in campaign_patch, "Campaign save normalization does not guard the expected three ID filters")

battle_patch = read(ROOT / "ApplySummoningSystem.py")
require('private string squadBuildError;' in battle_patch, "BattlePrototype has no assigned-squad diagnostic state")
require('int assignedCount = 0;' in battle_patch and 'int invalidCount = 0;' in battle_patch, "Assigned squad validation counters are missing")
require('if (assignedCount > 0 && (invalidCount > 0 || allies.Count != assignedCount))' in battle_patch, "Battle builder can silently start with only part of an assigned squad")
require('allies.Clear();' in battle_patch and 'squadBuildError' in battle_patch, "Invalid assigned squad is not rejected with a diagnostic")
require('if (allyIndex == 0 && !hasAssignedSquad)' in battle_patch, "Starter fallback must only be used when no collection squad is assigned")


require("is the sole cooldown counter for catalog abilities" in read(ROOT / "Abilities/README.md"), "Ability cooldown ownership is undocumented")
require("ApplyAbilitySystem.py" in art, "Ability installer is not called by final art/orchestration step")
require("validate_ability_system.py" in workflow, "Ability validator is not wired into CI")
require("ApplyAbilitySystem.py" in workflow, "Ability runtime installer is not represented in CI workflow")
require("migrate_ability_catalog.py" in workflow, "Catalog migrator is not syntax-checked in CI")
require("НЕ ТРОГАТЬ" not in installer, "Installer must never write into protected Unity source")
require("migrate_catalog" in installer, "Installer does not generate the migrated catalog")
require("signatureSkill" in read(ROOT / "Abilities/README.md"), "Compatibility boundary is undocumented")

for marker in (
    "class PassiveEventPolicy", "IsOwnerRelevant", "class PassiveTargetResolver",
    "EnemySingle", "AllySingle", "AllyLowestHpRatio", "SelfOrAlly",
    "class PassiveDeathEventTracker", "TryMark", "ReferenceEquals",
    "case PassiveTrigger.BattleStart:", "case PassiveTrigger.TurnStart:",
    "return ReferenceEquals(owner, passiveEvent.Source);",
    "ReferenceEquals(owner, passiveEvent.Source) ||",
    "trigger == PassiveTrigger.AllyDeath",
    "ownerTeam.Value == deadTeam.Value", "ownerTeam.Value != deadTeam.Value"
):
    require(marker in policies, "Passive runtime policy missing " + marker)
require("PassiveRuntimePolicies.cs" in installer and "GLIKA.Summoners.Abilities" in installer,
        "Ability installer must copy policy helpers and create the runtime assembly")
require("public PassiveEventBus(Func<float> randomValue = null)" in passives and "randomValue()" in passives and "Chance <= 0f" in passives,
        "Passive event bus must expose an injectable deterministic chance source")
for marker in (
    "PassiveEventPolicy.IsOwnerRelevant", "PassiveTargetResolver.Resolve",
    "passiveDeathEventsSent.TryMark(dead)", "PassiveRuntimePlayModeTests.cs",
    "GLIKA.Summoners.Abilities", "EventPolicy_CoversAllTenLifecycleTriggers",
    "EventBus_DispatchesOnlyToOwnersParticipatingInTheEvent",
    "EventBus_KeepsRuntimeStateIndependentForOwnersSharingPassiveId",
    "EventBus_FailedEffectDoesNotConsumeActivationOrCooldown",
    "public bool ApplyResult = true;", "return ApplyResult;",
    "EventBus_EnforcesInternalCooldownOnOwnerTurns", "EventBus_UsesDeterministicChanceSource",
    "EventBus_EnforcesPerBattleActivationLimit", "TargetResolver_UsesValidSelectedTargetsAndSafeFallbacks",
    "DeathTracker_EmitsEachCombatantDeathOnlyOncePerBattle"
):
    require(marker in passive_integration, "Passive PlayMode test integration missing " + marker)

for marker in (
    "GLIKA_AbilityCatalog.v2", "JsonUtility.FromJson<PassiveCatalogRoot>",
    "PassiveDefinition.TryCreateFromCatalog", "passiveEventBus.Register(unit, definition, state)",
    "public bool CanTrigger(PassiveDefinition passive, object ownerObject, PassiveEvent passiveEvent)",
    "public bool CanTrigger(PassiveDefinition passive, object ownerObject, PassiveEvent passiveEvent)",
    "TryApply(PassiveDefinition passive, object ownerObject, PassiveEvent passiveEvent)",
    "eventTarget = passiveEvent.Source as Combatant",
    "PassiveTrigger.BattleStart", "PassiveTrigger.TurnStart", "PassiveTrigger.BeforeAttack",
    "PassiveTrigger.AfterAttack", "PassiveTrigger.BeforeDamage", "PassiveTrigger.AfterDamage",
    "PassiveTrigger.AfterHeal", "PassiveTrigger.AllyDeath", "PassiveTrigger.EnemyDeath",
    "PassiveTrigger.TurnEnd", "TickPassiveOwner(active)", "turnQueue", "turn_start_pattern = re.compile(", "passiveEventBus.Clear()",
    "passiveDeathEventsSent", "passiveDispatchInProgress", "DispatchPassiveDeathEvents",
    "if(target.IsAlly != caster.IsAlly)", "if(target.IsAlly == caster.IsAlly)"
):
    require(marker in passive_integration, "Passive battle integration missing " + marker)
require("ApplyPassiveBattleIntegration.py" in workflow,
        "Passive battle integration patch is not wired into the CI workflow")
pycompile_line = next((line for line in workflow.splitlines() if "run: python -m py_compile" in line), "")
require("ApplyPassiveBattleIntegration.py" in pycompile_line,
        "Passive battle integration patch is not syntax-checked in CI")
apply_lines = [i for i, line in enumerate(workflow.splitlines())
               if "python GLIKA-SUMMONERS-PATCHES/ApplyPassiveBattleIntegration.py" in line]
require(len(apply_lines) == 4,
        "Passive battle integration must run in all four Unity patch sequences")
for index in apply_lines:
    lines = workflow.splitlines()
    require(index > 0 and "ApplyAutoBattle.py" in lines[index - 1],
            "Passive battle integration must run after combat and auto-battle patches")

if errors:
    for error in errors: print("FAIL: " + error)
    print(f"RESULT: FAIL ({len(errors)} error(s))")
    sys.exit(1)
print(f"PASS: {len(creatures)} legacy signature skills have migration mappings; active executor and passive event contracts are present.")
print("PASS: generated BattlePrototype routes catalog signature skills through AbilityExecutor and ticks runtime cooldown.")
print("PASS: generated battle patch loads catalog passives, registers owners and wires all ten lifecycle triggers.")
print("NOTE: the current 30-creature catalog has no configured passives; PlayMode and physical-device coverage remain outstanding.")
