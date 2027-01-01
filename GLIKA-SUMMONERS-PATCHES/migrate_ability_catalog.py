#!/usr/bin/env python3
"""Read-only v1 -> v2 ability catalog migration; never rewrites the source catalog."""
from __future__ import annotations
import json
from pathlib import Path

EFFECTS = {
    "Damage": "Damage", "Heal": "Heal", "Shield": "Shield", "Buff": "BuffAttack",
    "ApplyBurn": "ApplyBurn", "Freeze": "Freeze", "Stun": "Stun", "Cleanse": "Cleanse",
}
TARGETS = {
    "EnemySingle": "EnemySingle",
    "AllyLowestHpRatio": "AllyLowestHpRatio",
    "SelfOrAlly": "SelfOrAlly",
}

def migrate_catalog(source: dict) -> dict:
    if source.get("schemaVersion") != 1:
        raise ValueError("Only CreatureCatalog schemaVersion 1 can be migrated")
    creatures = []
    for creature in source.get("creatures", []):
        legacy = creature.get("signatureSkill")
        if not isinstance(legacy, dict):
            raise ValueError(f"{creature.get('id', '<unknown>')}: signatureSkill is missing")
        effect = legacy.get("effect")
        target = legacy.get("targetRule")
        if effect not in EFFECTS or target not in TARGETS:
            raise ValueError(f"{creature.get('id')}: unsupported legacy effect/target: {effect}/{target}")
        ability = {
            "id": legacy["id"],
            "name": legacy["name"],
            "kind": "Active",
            "effect": EFFECTS[effect],
            "power": legacy["power"],
            "cooldownTurns": legacy["cooldownTurns"],
            "targetRule": TARGETS[target],
            "resource": "None",
            "resourceCost": 0,
            "durationTurns": legacy.get("durationTurns", 0),
            "secondaryPower": legacy.get("secondaryPower", 0),
            "maxTargets": 2 if legacy.get("chainToNextEnemy", False) else 1,
            "chainToNextTarget": legacy.get("chainToNextEnemy", False),
            "chainPowerRatio": legacy.get("chainDamageRatio", 0.5),
        }
        migrated = dict(creature)
        migrated["abilities"] = [ability]
        migrated["passives"] = list(creature.get("passives") or [])
        # Keep signatureSkill intact for rollback and older runtime consumers.
        creatures.append(migrated)
    result = dict(source)
    result["schemaVersion"] = 2
    result["migration"] = {"fromSchemaVersion": 1, "strategy": "signatureSkill-to-abilities", "preserveLegacy": True}
    result["creatures"] = creatures
    return result

def main() -> None:
    root = Path(__file__).resolve().parent
    source_path = root / "Data/CreatureCatalog.v1.json"
    output_path = root.parent / "GLIKA-SUMMONERS-UNITY/Assets/Resources/GLIKA_AbilityCatalog.v2.json"
    source = json.loads(source_path.read_text(encoding="utf-8"))
    migrated = migrate_catalog(source)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(migrated, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Migrated {len(migrated['creatures'])} creatures to v2 ability catalog; source preserved.")

if __name__ == "__main__":
    main()
