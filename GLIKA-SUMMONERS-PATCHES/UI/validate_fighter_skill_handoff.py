#!/usr/bin/env python3
"""Read-only end-to-end audit for the GLIKA fighter -> battle handoff.

Run from repository root. This checks the protected Unity source, the disposable
runtime patch generator, the collection/squad modules and the current JSON catalog.
It never edits files.
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path

PATCH_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = PATCH_ROOT.parent
PROJECT = REPO_ROOT / "НЕ ТРОГАТЬ" / "GLIKA-SUMMONERS-UNITY"
BATTLE = PROJECT / "Assets/_Project/Scripts/Battle/BattlePrototype.cs"
FACTORY = PROJECT / "Assets/Editor/GlikaSummonersAssetFactory.cs"
CREATURE = PROJECT / "Assets/_Project/Scripts/Creatures/CreatureDefinition.cs"
SKILL = PROJECT / "Assets/_Project/Scripts/Creatures/SkillDefinition.cs"
CAMPAIGN = PROJECT / "Assets/_Project/Scripts/Campaign/CampaignProgress.cs"
GENERATOR = PATCH_ROOT / "ApplySummoningSystem.py"
CATALOG = PATCH_ROOT / "Data/CreatureCatalog.v1.json"
COLLECTION = PATCH_ROOT / "Collection/CollectionRosterService.cs"

errors: list[str] = []
warnings: list[str] = []

def require(condition: bool, message: str) -> None:
    if not condition:
        errors.append(message)

def read(path: Path) -> str:
    if not path.is_file():
        errors.append("Missing required file: " + str(path))
        return ""
    return path.read_text(encoding="utf-8")

battle, factory, creature, skill, campaign, generator, collection = map(
    read, (BATTLE, FACTORY, CREATURE, SKILL, CAMPAIGN, GENERATOR, COLLECTION)
)

# A. Base starter stats: the current battle roster and editor asset factory must agree.
roster_pattern = re.compile(
    r'new CreatureSpec\("([A-Z_]+)",\s*"([A-Z]+)",\s*(\d+),\s*(\d+),\s*(\d+),\s*(\d+)'
)
factory_creature_pattern = re.compile(
    r'CreateCreature\("([A-Z_]+)",\s*CreatureElement\.\w+,\s*CreatureRole\.\w+,\s*'
    r'(\d+),\s*(\d+),\s*(\d+),\s*(\d+)'
)
roster_section = battle.split("private static readonly CreatureSpec[] PlayerRoster", 1)[1].split("private static readonly CreatureSpec[] EnemyRoster", 1)[0] if "private static readonly CreatureSpec[] PlayerRoster" in battle and "private static readonly CreatureSpec[] EnemyRoster" in battle else ""
roster = {m.group(1): tuple(map(int, m.groups()[2:])) for m in roster_pattern.finditer(roster_section)}
factory_stats = {m.group(1): tuple(map(int, m.groups()[1:])) for m in factory_creature_pattern.finditer(factory)}
require(len(roster) == 5, f"Expected 5 legacy starter fighters; parsed {len(roster)}")
require(set(roster) == {"IGNIS", "SHIP", "BRUM", "FROST", "VOLT"},
        "Legacy starter roster IDs do not match the five expected fighters")
for fighter, stats in roster.items():
    require(factory_stats.get(fighter) == stats,
            f"{fighter}: ScriptableObject factory stats {factory_stats.get(fighter)} != battle stats {stats}")

# B. Check the dormant ScriptableObject skill factory against actual legacy battle behavior.
skill_pattern = re.compile(
    r'CreateSkill\("(Skill_[A-Za-z0-9_]+)",\s*"([^"]+)",\s*"[^"]*",\s*SkillEffect\.(\w+),\s*'
    r'(\d+),\s*(\d+),\s*(\d+)(?:,\s*(\d+))?(?:,\s*(true|false))?(?:,\s*([0-9.]+)f?)?\)'
)
factory_skills = {
    m.group(1): (
        m.group(2), m.group(3), int(m.group(4)), int(m.group(5)), int(m.group(6)),
        int(m.group(7) or 0), (m.group(8) or "false").lower() == "true",
        float(m.group(9) or 0.5),
    )
    for m in skill_pattern.finditer(factory)
}
legacy_expected = {
    "Skill_IGNIS_Flame": ("ApplyBurn", 48, 3, 3),
    "Skill_SHIP_Renewal": ("HealLowestAlly", 40, 3, 0),
    "Skill_BRUM_Aegis": ("GrantShield", 55, 3, 0),
    "Skill_FROST_AbsoluteZero": ("Freeze", 38, 3, 1),
    "Skill_VOLT_Overload": ("Stun", 42, 3, 1),
}
for key, expected in legacy_expected.items():
    actual = factory_skills.get(key)
    require(actual is not None, f"Missing legacy starter skill asset factory entry: {key}")
    if actual is not None:
        actual_contract = (actual[1], actual[2], actual[3], actual[4])
        if actual_contract != expected:
            warnings.append(f"{key}: factory contract {actual_contract} differs from legacy battle {expected}")

ignis_skill = factory_skills.get("Skill_IGNIS_Flame")
volt_skill = factory_skills.get("Skill_VOLT_Overload")
require(ignis_skill is not None and ignis_skill[5] == 10,
        "IGNIS ScriptableObject must configure 10 burn damage per tick")
require(volt_skill is not None and volt_skill[6] and abs(volt_skill[7] - 0.5) < 0.001,
        "VOLT ScriptableObject must configure a half-power chain to a second enemy")

# B1. The protected Unity source must actually consume its ScriptableObject definitions in combat.
require('Resources.LoadAll<CreatureDefinition>("GLIKA/Creatures")' in battle,
        "Battle does not load starter CreatureDefinition assets from Resources")
require("SignatureSkill=ally && spec.Definition != null ? spec.Definition.SignatureSkill : null" in battle,
        "Runtime Combatant does not receive CreatureDefinition.SignatureSkill")
require("private bool ExecuteSignatureSkill(Combatant caster, Combatant selected)" in battle,
        "The ScriptableObject skill dispatcher is missing from BattlePrototype")
for effect in ("Damage", "HealLowestAlly", "GrantShield", "ApplyBurn", "Freeze", "Stun"):
    require("case SkillEffect." + effect + ":" in battle,
            "The ScriptableObject skill dispatcher is missing effect " + effect)
require("active.SignatureSkill.Cooldown" in battle and "skill.Duration" in battle and
        "skill.SecondaryPower" in battle and "skill.ChainToNextEnemy" in battle,
        "Battle does not read cooldown, duration, burn tick and chain settings from skill assets")
require("private void ApplyPlayerControl(Combatant target, bool freeze, int duration = 1)" in battle,
        "Control effects do not preserve the configured skill duration")
require("public void SelectAlly(int lane)" in battle and "battle.SelectAlly(lane)" in battle,
        "Support skills cannot select another living ally")
require('action == "attack" && (target == null || target.IsAlly)' in battle,
        "Normal attacks are not protected from friendly fire")

# B1b. Duplicate collection copies must keep their own health state.
require("HasHealthSnapshot" in collection and "HealthPermille" in collection,
        "Collection entries do not persist a per-instance health snapshot")
require("public static int GetHealthPermille(string instanceId)" in collection and
        "public static bool SaveSquadHealth(string[] instanceIds" in collection,
        "CollectionRosterService is missing per-instance health load/save methods")
require("InstanceId=spec.InstanceId" in generator and
        "instance.Level," in generator and
        "instance.CreatureId, instance.InstanceId, creatureDefinition" in generator,
        "The generated battle runtime does not carry collection level, CreatureId and InstanceId into Combatant")
require("SkillDurationTurns" in generator and "SkillSecondaryPower" in generator and
        "SkillChainToNextEnemy" in generator and "SkillChainDamageRatio" in generator,
        "The generated runtime does not transfer duration, secondary damage and chain settings")
require("ApplyPlayerControl(enemyTarget,true,durationTurns)" in generator and
        "ApplyPlayerControl(enemyTarget,false,durationTurns)" in generator and
        "chains " in generator,
        "The generated runtime is missing configured freeze/stun or chain behavior")
require("Ally Target Marker" in generator and "Enemy Target Marker" in generator and
        "targetMarkers.TryGetValue(selectedTarget,out var marker))marker.SetActive(true);" in generator,
        "The generated runtime does not visibly mark selected ally targets")
require("int appliedDuration = Mathf.Max(1, duration);" in generator and
        "appliedDuration + durationLabel" in generator,
        "The generated control-effect log does not report configured duration")
require("CollectionRosterService.GetHealthPermille(spec.InstanceId)" in generator and
        "CollectionRosterService.SaveSquadHealth" in generator and
        "bool healthSaved = CollectionRosterService.SaveSquadHealth" in generator,
        "The generated battle runtime does not load and save health per collection instance after successful victory")

# B2. Ensure the disposable build corrects known starter ScriptableObject mismatches.
for marker, label in (
    ("SkillEffect.ApplyBurn, 48, 3, 3", "IGNIS burn duration normalization"),
    ("SkillEffect.HealLowestAlly, 40, 3, 0", "SHIP heal amount normalization"),
    ("SkillEffect.GrantShield, 55, 3, 0", "BRUM shield amount normalization"),
    ("factory_path.write_text(factory_text", "write-back into disposable project copy"),
):
    require(marker in generator, "Generated starter skill assets are not normalized: " + label)

# C. Validate the actual generated collection-to-battle handoff.
for marker, label in (
    ("CollectionRosterService.GetAll()", "owned collection lookup"),
    ("SquadRosterService.GetSlots()", "five-slot squad lookup"),
    ("SummonService.TryGetCreatureStats(instance.CreatureId", "base stat lookup by stable ID"),
    ("SummonService.TryGetCreatureSkillData(instance.CreatureId", "signature skill lookup by stable ID"),
    ("new CreatureSpec(name, element.ToUpperInvariant()", "CreatureSpec construction from catalog data"),
    ("CreatureId=spec.CreatureId", "stable ID transfer into Combatant"),
    ("instance.Level,", "collection level transfer into CreatureSpec"),
    ("instance.CreatureId, instance.InstanceId, creatureDefinition", "collection stable ID and instance ID transfer"),
    ("ApplyCatalogSignatureSkill", "catalog skill dispatcher"),
    ("public void SelectAlly(int lane)", "ally target selection for support skills"),
    ("battle.SelectAlly(lane)", "ally model click routing"),
    ("target.IsAlly)) target=enemies.FirstOrDefault", "friendly-fire guard when an ally is selected"),
    ("if(caster.AbilityState==null) caster.AbilityState=new AbilityRuntimeState(definition.Id)",
     "runtime cooldown state initialization"),
    ("AbilityExecutor.TryExecute(request,new BattleAbilityContext(this))", "catalog ability execution through AbilityExecutor"),
    ("if(success) caster.Cooldown=caster.AbilityState.CooldownRemaining",
     "legacy HUD cooldown synchronization from runtime state"),
    ("CollectionRosterService.GrantSquadExperience", "squad XP award"),
    ("if (saved && firstClear)", "first-clear reward gate"),
):
    require(marker in generator, "Runtime handoff patch is missing " + label)

# A missing skill or unknown effect must fail closed, never become a generic damage skill.
require("Missing or invalid signature skill" in generator,
        "Missing signature skill is not rejected with a diagnostic")
require("UNSUPPORTED SKILL EFFECT" in generator,
        "Unknown signature-skill effects are not rejected safely")
require('if(effect!="damage" && effect!="applyburn" && effect!="freeze" && effect!="stun")' in generator,
        "Unknown effect guard is not present before the supported damage/control dispatch")

# Stable IDs must be used for progression, saved health and equipment lookup.
for marker, label in (
    ("CampaignProgress.GetCreatureLevel(spec.CreatureId ?? spec.Name)", "level lookup by stable ID"),
    ("CampaignProgress.GetEquippedEquipment(spec.CreatureId ?? spec.Name)", "equipment lookup by stable ID"),
    ("CampaignProgress.GetCreatureHealthPermille(spec.CreatureId ?? spec.Name)", "health restore by stable ID"),
    ("string[] partyIds = allies.Select(x => string.IsNullOrEmpty(x.CreatureId) ? x.Name : x.CreatureId).ToArray();",
     "stable IDs passed to victory health save"),
    ("catalog creature health IDs", "CampaignProgress health validation for catalog IDs"),
):
    require(marker in generator, "Stable-ID persistence is missing " + label)

require("public int Level = 1;" in collection and "GrantSquadExperience" in collection,
        "Collection instance level/experience is missing")
require("SummonService.TryGetCreatureStats(creatureId" in generator,
        "CampaignProgress does not validate catalog IDs before persisting health")

# D. Validate JSON catalog shape and every fighter's stats/skill.
if CATALOG.is_file():
    try:
        catalog = json.loads(CATALOG.read_text(encoding="utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        errors.append("CreatureCatalog.v1.json is invalid: " + str(exc))
        catalog = {}
else:
    catalog = {}
    errors.append("Missing current JSON creature catalog")

creatures = catalog.get("creatures", []) if isinstance(catalog, dict) else []
ids = [x.get("id") for x in creatures if isinstance(x, dict)]
require(len(creatures) == 30, f"Expected the current 30-record draft batch; found {len(creatures)}")
require(len(ids) == len(set(ids)) and all(isinstance(x, str) and x.startswith("GLK-") for x in ids),
        "Catalog IDs are missing, duplicated or not stable GLK-* identifiers")
supported_effects = {"Damage", "Heal", "Shield", "Buff", "ApplyBurn", "Freeze", "Stun"}
effect_counts: Counter[str] = Counter()
skill_ids: list[str] = []
supported_targets = {"EnemySingle", "AllyLowestHpRatio", "SelfOrAlly"}
for index, item in enumerate(creatures):
    label = item.get("id", f"creatures[{index}]")
    stats = item.get("stats") or {}
    for stat in ("hp", "attack", "defense", "speed"):
        value = stats.get(stat)
        require(type(value) is int and value > 0, f"{label}: {stat} must be a positive integer")
    sig = item.get("signatureSkill") or {}
    effect = sig.get("effect")
    target_rule = sig.get("targetRule")
    skill_id = sig.get("id")
    effect_counts[str(effect)] += 1
    skill_ids.append(skill_id)
    require(isinstance(skill_id, str) and bool(skill_id), f"{label}: stable signature skill ID is missing")
    require(effect in supported_effects, f"{label}: unsupported catalog skill effect {effect!r}")
    require(target_rule in supported_targets, f"{label}: unsupported target rule {target_rule!r}")
    expected_target = {"Damage": "EnemySingle", "ApplyBurn": "EnemySingle",
                       "Freeze": "EnemySingle", "Stun": "EnemySingle",
                       "Heal": "AllyLowestHpRatio", "Shield": "SelfOrAlly",
                       "Buff": "SelfOrAlly"}.get(effect)
    require(target_rule == expected_target,
            f"{label}: {effect} must use target rule {expected_target}, got {target_rule!r}")
    require(bool(sig.get("name")) and bool(target_rule),
            f"{label}: signature skill name or target rule is missing")
    require(isinstance(sig.get("power"), (int, float)) and not isinstance(sig.get("power"), bool)
            and sig.get("power") > 0, f"{label}: skill power must be positive")
    require(type(sig.get("cooldownTurns")) is int and sig.get("cooldownTurns") >= 1,
            f"{label}: skill cooldown must be at least one turn")
    duration = sig.get("durationTurns", 0)
    secondary = sig.get("secondaryPower", 0)
    chain = sig.get("chainToNextEnemy", False)
    chain_ratio = sig.get("chainDamageRatio", 0.5)
    require(type(duration) is int and duration >= 0, f"{label}: invalid durationTurns")
    require(type(secondary) is int and secondary >= 0, f"{label}: invalid secondaryPower")
    require(type(chain) is bool, f"{label}: chainToNextEnemy must be boolean")
    require(isinstance(chain_ratio, (int, float)) and 0 <= chain_ratio <= 1,
            f"{label}: invalid chainDamageRatio")
    if effect == "ApplyBurn":
        require(duration >= 1 and secondary >= 1, f"{label}: ApplyBurn needs duration and secondary damage")
    if effect in {"Freeze", "Stun"}:
        require(duration >= 1, f"{label}: {effect} needs duration")
    if chain:
        require(effect == "Stun" and chain_ratio > 0, f"{label}: chain is only valid for Stun")

if creatures:
    require(len(skill_ids) == len(set(skill_ids)), "Catalog signature skill IDs are duplicated")
    if set(effect_counts) - supported_effects:
        errors.append("Catalog contains skill effects the runtime cannot execute")
    if not any(x.get("signatureSkill", {}).get("effect") == "Damage" for x in creatures):
        errors.append("Catalog has no damage skill")
    if effect_counts:
        print("Catalog skill effects: " + ", ".join(f"{k}={v}" for k, v in sorted(effect_counts.items())))

# E. Be explicit about the two parallel fighter data models.
if "CreatureDefinition" not in generator and ".SignatureSkill" not in generator:
    warnings.append("CreatureDefinition/SkillDefinition ScriptableObjects are not consumed by the current summoned-squad runtime")
if not {"ApplyBurn", "Freeze", "Stun"}.issubset(set(effect_counts)):
    warnings.append("The JSON catalog still lacks one or more control/secondary effects (ApplyBurn, Freeze, Stun)")
if any(factory_skills.get(k) and factory_skills[k][2:5] != legacy_expected[k][1:] for k in legacy_expected):
    warnings.append("Legacy ScriptableObject skill factory values differ from the current hard-coded starter skill contract")
# Summoned squad health is stored per InstanceId; legacy starter fallback remains keyed by stable CreatureId.

print("GLIKA fighter-to-battle audit")
print(f"Legacy starter stats parsed: {len(roster)}; starter skill definitions parsed: {len(factory_skills)}")
print(f"Catalog creatures: {len(creatures)} / target {catalog.get('targetRoster', {}).get('total', 0)}")
for item in warnings:
    print("WARN: " + item)
for item in errors:
    print("FAIL: " + item)
if errors:
    print(f"RESULT: FAIL ({len(errors)} error(s), {len(warnings)} warning(s))")
    sys.exit(1)
print(f"RESULT: PASS ({len(warnings)} warning(s)); static audit only, not a Unity build or gameplay test")
