#!/usr/bin/env python3
"""Fix idempotent rune equip requests in the disposable Unity project copy."""
from pathlib import Path

path = Path("GLIKA-SUMMONERS-UNITY/Assets/_Project/Scripts/Campaign/CampaignProgress.cs")
if not path.is_file():
    raise SystemExit("Rune equip fix requires the generated CampaignProgress.cs")

source = path.read_text(encoding="utf-8")
old = """            var rune = RuneCatalog.Get(runeId);
            if (rune == null || rune.Slot != slot || GetInventoryQuantity(runeId) <= 0) return false;
            var currentSlot = Array.Find(current.EquippedRunes, x => x != null && x.InstanceId == instanceId && x.Slot == slot);
            if (currentSlot != null && currentSlot.RuneId == runeId) return true;"""
new = """            var rune = RuneCatalog.Get(runeId);
            if (rune == null || rune.Slot != slot) return false;
            var currentSlot = Array.Find(current.EquippedRunes, x => x != null && x.InstanceId == instanceId && x.Slot == slot);
            // Re-equipping the rune already in this slot is a successful no-op;
            // its inventory quantity is correctly zero while it is equipped.
            if (currentSlot != null && currentSlot.RuneId == runeId) return true;
            if (GetInventoryQuantity(runeId) <= 0) return false;"""
if source.count(old) != 1:
    raise SystemExit("Rune equip fix expected exactly one original validation block")
path.write_text(source.replace(old, new, 1), encoding="utf-8")
print("Fixed idempotent EquipRune behavior.")
