#!/usr/bin/env python3
"""Static contract checks for instance-bound equipment and collection selection."""
from pathlib import Path
import argparse

parser = argparse.ArgumentParser()
parser.add_argument("--project", default="GLIKA-SUMMONERS-UNITY")
args = parser.parse_args()
root = Path(args.project)
campaign_path = root / "Assets/_Project/Scripts/Campaign/CampaignProgress.cs"
collection_path = root / "Assets/_Project/Scripts/Summoning/CollectionRosterService.cs"
ui_path = root / "Assets/_Project/Scripts/Summoning/CollectionRosterPanel.cs"
battle_path = root / "Assets/_Project/Scripts/Battle/BattlePrototype.cs"
editmode_test_path = root / "Assets/Tests/EditMode/EquipmentInstancePersistenceTests.cs"
editmode_asmdef_path = root / "Assets/Tests/EditMode/GLIKA.Summoners.EditModeTests.asmdef"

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

if "string.IsNullOrEmpty(x.InstanceId) && x.CreatureId == creatureId" not in campaign:
    raise SystemExit("Legacy equip lookup can still mutate a summoned instance")
if "x.ItemId == itemId && x != alreadyEquipped" not in campaign:
    raise SystemExit("Legacy equipment API does not enforce item uniqueness across instances")
if "x.InstanceId != instanceId" not in campaign:
    raise SystemExit("Instance equipment UI guard does not account for legacy-owned items")
if "usedCreatures.Contains(entry.CreatureId)" in campaign:
    raise SystemExit("Legacy creature-only equipment uniqueness is still active")

summon_api_signatures = (
    "public static bool GrantBasicSummonScroll(",
    "public static bool TryConsumeBasicSummonScroll(",
    "public static bool GrantSummonScroll(",
    "public static bool TryConsumeSummonScroll(",
    "private static bool IsSupportedSummonScroll(",
    "public static bool HasOwnedCreature(",
    "public static string[] GetOwnedCreatureIds(",
    "public static bool TryGrantStarterRare(",
    "public static bool TryGrantSummonReward(",
)
for signature in summon_api_signatures:
    if campaign.count(signature) != 1:
        raise SystemExit("CampaignProgress summon API must be declared exactly once: " + signature)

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

if "currentEquipment.Id == item.Id" not in ui:
    raise SystemExit("Collection UI can repurchase an item already equipped by the selected instance")
if "IsEquipmentEquippedByAnotherInstance(item.Id, entry.InstanceId)" not in ui:
    raise SystemExit("Collection UI does not prevent equipping one item ID on two instances")
if "CampaignProgress.EquipEquipmentForInstance(entry.InstanceId, entry.CreatureId, item.Id)" not in ui:
    raise SystemExit("Collection UI does not call the instance-bound equip operation")
if "CampaignProgress.UnequipEquipmentForInstance(entry.InstanceId)" not in ui:
    raise SystemExit("Collection UI does not return equipment through the instance-bound unequip operation")

equip_start = campaign.find("public static bool EquipEquipmentForInstance(")
equip_end = campaign.find("public static bool UnequipEquipmentForInstance(", equip_start)
unequip_start = equip_end
unequip_end = campaign.find("public static bool MigrateLegacyEquipmentToInstances(", unequip_start)
if min(equip_start, equip_end, unequip_end) < 0:
    raise SystemExit("Could not isolate generated equip/unequip transaction methods")
equip_body = campaign[equip_start:equip_end]
unequip_body = campaign[unequip_start:unequip_end]
for token in ("ChangeInventoryQuantity(already.ItemId, 1)", "ChangeInventoryQuantity(itemId, -1)", "if (Save()) return true"):
    if token not in equip_body:
        raise SystemExit("Equip transaction is missing inventory/save operation: " + token)
for token in ("ChangeInventoryQuantity(equipped.ItemId, 1)", "if (Save()) return true"):
    if token not in unequip_body:
        raise SystemExit("Unequip transaction is missing inventory/save operation: " + token)

if "GetEquippedEquipmentForInstance(spec.InstanceId)" not in battle:
    raise SystemExit("Battle does not resolve equipment by collection InstanceId")

if not editmode_test_path.is_file() or not editmode_asmdef_path.is_file():
    raise SystemExit("Equipment EditMode tests were not copied into the disposable Unity project")
editmode_tests = editmode_test_path.read_text(encoding="utf-8")
for token in ("DuplicateCreatureInstancesKeepDifferentEquipmentAfterReload",
              "SameItemCannotBeEquippedOnTwoInstancesAndUnequipReturnsIt",
              "LegacyEquipmentApiCannotReadOrReplaceInstanceBoundEquipment",
              "LegacyCreatureBoundEquipmentMigratesToFirstStableInstance"):
    if token not in editmode_tests:
        raise SystemExit("Equipment EditMode coverage missing: " + token)

print("PASS: instance-bound equipment model, migration, collection selection and battle lookup.")
