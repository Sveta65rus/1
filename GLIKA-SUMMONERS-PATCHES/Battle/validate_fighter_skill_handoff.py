#!/usr/bin/env python3
"""Read-only consistency checks for GLIKA: SUMMONERS fighter/skill handoff.

Run from repository root:
  python GLIKA-SUMMONERS-PATCHES/validate_fighter_skill_handoff.py
The script never edits Unity assets or project files.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path("НЕ ТРОГАТЬ/GLIKA-SUMMONERS-UNITY")
BATTLE = ROOT / "Assets/_Project/Scripts/Battle/BattlePrototype.cs"
FACTORY = ROOT / "Assets/Editor/GlikaSummonersAssetFactory.cs"
CREATURE = ROOT / "Assets/_Project/Scripts/Creatures/CreatureDefinition.cs"
SKILL = ROOT / "Assets/_Project/Scripts/Creatures/SkillDefinition.cs"
PROGRESS = ROOT / "Assets/_Project/Scripts/Campaign/CampaignProgress.cs"

errors: list[str] = []
warnings: list[str] = []

def read(path: Path) -> str:
    if not path.is_file():
        errors.append(f"Missing required file: {path}")
        return ""
    return path.read_text(encoding="utf-8")

battle, factory, creature, skill, progress = map(
    read, (BATTLE, FACTORY, CREATURE, SKILL, PROGRESS)
)

# 1) Compare base battle roster stats with generated ScriptableObject definitions.
roster_pattern = re.compile(
    r'new CreatureSpec\("([A-Z_]+)",\s*"([A-Z]+)",\s*(\d+),\s*(\d+),\s*(\d+),\s*(\d+)'
)
factory_creature_pattern = re.compile(
    r'CreateCreature\("([A-Z_]+)",\s*CreatureElement\.\w+,\s*CreatureRole\.\w+,\s*'
    r'(\d+),\s*(\d+),\s*(\d+),\s*(\d+)'
)
roster = {m.group(1): tuple(map(int, m.groups()[2:])) for m in roster_pattern.finditer(battle)}
assets = {m.group(1): tuple(map(int, m.groups()[1:])) for m in factory_creature_pattern.finditer(factory)}
if not roster:
    errors.append("Could not parse PlayerRoster from BattlePrototype.cs")
if not assets:
    errors.append("Could not parse CreateCreature entries from GlikaSummonersAssetFactory.cs")
for creature_id, stats in roster.items():
    if creature_id not in assets:
        errors.append(f"{creature_id}: missing generated CreatureDefinition entry")
    elif assets[creature_id] != stats:
        errors.append(f"{creature_id}: battle stats {stats} != asset factory stats {assets[creature_id]}")
for creature_id in sorted(set(assets) - set(roster)):
    warnings.append(f"{creature_id}: asset exists but is not in the current battle starter roster")

# 2) Compare skill data against actual hard-coded runtime effects.
skill_pattern = re.compile(
    r'CreateSkill\("(Skill_[A-Z_]+)",\s*"([^"]+)",\s*"[^"]*",\s*SkillEffect\.(\w+),\s*(\d+),\s*(\d+),\s*(\d+)\)'
)
skills = {m.group(1): {
    "name": m.group(2), "effect": m.group(3),
    "power": int(m.group(4)), "cooldown": int(m.group(5)), "duration": int(m.group(6))
} for m in skill_pattern.finditer(factory)}
expected = {
    "Skill_IGNIS_Flame": ("ApplyBurn", 48, 3, 3),
    "Skill_SHIP_Renewal": ("HealLowestAlly", 40, 3, 0),
    "Skill_BRUM_Aegis": ("GrantShield", 55, 3, 0),
    "Skill_FROST_AbsoluteZero": ("Freeze", 38, 3, 1),
    "Skill_VOLT_Overload": ("Stun", 42, 3, 1),
}
for key, wanted in expected.items():
    actual = skills.get(key)
    if actual is None:
        errors.append(f"{key}: no skill factory entry")
        continue
    actual_tuple = (actual["effect"], actual["power"], actual["cooldown"], actual["duration"])
    if actual_tuple != wanted:
        errors.append(f"{key}: factory {actual_tuple} != current runtime contract {wanted}")

# 3) Detect whether the battle runtime consumes the data assets yet.
build_start = battle.find("private void BuildCombatants")
build_end = battle.find("private Combatant CreateCombatant", build_start)
build_block = battle[build_start:build_end] if build_start >= 0 and build_end > build_start else ""
action_start = battle.find("private void PlayerAction")
action_end = battle.find("private void ApplyPlayerControl", action_start)
action_block = battle[action_start:action_end] if action_start >= 0 and action_end > action_start else ""
if "CreatureDefinition" not in build_block and "Resources.Load" not in build_block:
    errors.append("Runtime gap: BuildCombatants does not resolve CreatureDefinition assets")
if "SkillDefinition" not in action_block and ".SignatureSkill" not in action_block:
    errors.append("Runtime gap: PlayerAction does not resolve SkillDefinition/SignatureSkill")
if "active.Cooldown=3" in action_block or "active.Cooldown = 3" in action_block:
    warnings.append("Runtime cooldown is still hard-coded to 3 rather than read from SkillDefinition")

# 4) Confirm stable IDs and migration-safe persistence fields exist.
for token in ("CreatureId", "CreatureProgress", "CreatureHealth", "SaveVersion"):
    if token not in progress:
        errors.append(f"CampaignProgress is missing expected persistence token: {token}")
if "CreatureId" not in creature or "SignatureSkill" not in creature:
    errors.append("CreatureDefinition lacks stable ID or SignatureSkill field")
if "Effect" not in skill or "Power" not in skill or "Cooldown" not in skill or "Duration" not in skill:
    errors.append("SkillDefinition is missing a required runtime field")

print("GLIKA fighter/skill handoff consistency report")
print(f"Starter fighters parsed: {len(roster)}; generated definitions parsed: {len(assets)}; skill assets parsed: {len(skills)}")
for item in warnings:
    print("WARN: " + item)
for item in errors:
    print("FAIL: " + item)
if errors:
    print(f"RESULT: FAIL ({len(errors)} issue(s), {len(warnings)} warning(s))")
    sys.exit(1)
print(f"RESULT: PASS ({len(warnings)} warning(s))")
