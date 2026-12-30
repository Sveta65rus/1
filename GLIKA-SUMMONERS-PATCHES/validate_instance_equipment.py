#!/usr/bin/env python3
"""Static contract checks for instance-bound equipment and collection selection."""
from pathlib import Path
import argparse

parser = argparse.ArgumentParser()
parser.add_argument("--project", default="GLIKA-SUMMONERS-UNITY")
args = parser.parse_args()
root = Path(args.project)
campaign_path = root / "Assets/_Project/Scripts/Summoning/CampaignProgress.cs"
collection_path = root / "Assets/_Project/Scripts/Summoning/CollectionRosterService.cs"
ui_path = root / "Assets/_Project/Scripts/Summoning/CollectionRosterPanel.cs"
battle_path = root / "Assets/_Project/Scripts/Battle/BattlePrototype.cs"

for path in (campaign_path, collection_path, ui_path, battle_path):
    if not path.is_file():
        raise SystemExit(f"Missing generated runtime file: {path}")

campaign = campaign_path.read_text(encoding="utf-8")
collection = collection_path.read_text(encoding="utf-8")
ui = ui_path.read_text(encoding="utf-8")
battle = battle_path.read_text(encoding="utf-8")

required_campaign = (
    "public string InstanceId;",
    "GetEquippedEquipmentForInstance(string instanceId)",
    "EquipEquipmentForInstance(string instanceId, string creatureId, string itemId)",
    "UnequipEquipmentForInstance(string instanceId)",
    "MigrateLegacyEquipmentToInstances(string[] creatureIds, string[] instanceIds)",
    "IsEquipmentEquippedByAnotherInstance(string itemId, string instanceId)",
)
for token in required_campaign:
    if token not in campaign:
        raise SystemExit("CampaignProgress missing instance-equipment contract: " + token)

if "SaveVersion = 5" not in campaign:
    raise SystemExit("Campaign save schema was not advanced to version 5")
if "usedOwners" not in campaign or "entry.InstanceId" not in campaign:
    raise SystemExit("Equipment normalization does not enforce per-instance ownership")
if "usedCreatures.Contains(entry.CreatureId)" in campaign:
    raise SystemExit("Legacy creature-only equipment uniqueness is still active")

if "MigrateLegacyEquipmentToInstances(" not in collection:
    raise SystemExit("Collection does not invoke legacy equipment migration")
if "OrderBy(x => x.AcquiredUtcTicks)" not in collection:
    raise SystemExit("Legacy gear migration is not deterministic")

for token in ("foreach (var copy in copies)", "Card(id, copy)",
              "BuyOrEquipSelected()", "UnequipSelected()", "RefreshEquipment("):
    if token not in ui:
        raise SystemExit("Collection UI missing per-instance equipment flow: " + token)
if "Best(owned, selectedId)" not in ui or "Selected(owned, selectedId, selectedInstanceId)" not in ui:
    raise SystemExit("Collection UI does not preserve the explicitly selected instance")

if "GetEquippedEquipmentForInstance(spec.InstanceId)" not in battle:
    raise SystemExit("Battle does not resolve equipment by collection InstanceId")

print("PASS: instance-bound equipment model, migration, collection selection and battle lookup.")
