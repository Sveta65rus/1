#!/usr/bin/env python3
"""Install persistent six-slot rune equipment, set bonuses and battle integration."""
from pathlib import Path

PROJECT = Path("GLIKA-SUMMONERS-UNITY/Assets/_Project/Scripts")
campaign_path = PROJECT / "Campaign/CampaignProgress.cs"
battle_path = PROJECT / "Battle/BattlePrototype.cs"
if not campaign_path.is_file() or not battle_path.is_file():
    raise SystemExit("Rune system requires CampaignProgress.cs and BattlePrototype.cs")

def replace_once(source, old, new, label):
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"Rune patch: expected one anchor for {label}, found {count}")
    return source.replace(old, new, 1)

# A rune is a slot-specific collectible. Each set has six pieces and a scaling 2/4/6-piece bonus.
rune_catalog = """using System;
using System.Collections.Generic;
using System.Linq;

namespace Glika.Summoners
{
    [Serializable]
    public sealed class RuneDefinition
    {
        public string Id, Name, SetId;
        public int Slot, Cost, Health, Attack, Defense, Speed;
        public RuneDefinition(string id, string name, string setId, int slot, int cost,
            int health, int attack, int defense, int speed)
        { Id=id; Name=name; SetId=setId; Slot=slot; Cost=cost; Health=health; Attack=attack; Defense=defense; Speed=speed; }
    }

    [Serializable]
    public struct RuneStatBonuses
    {
        public int Health, Attack, Defense, Speed;
        public float HealthPercent, AttackPercent, DefensePercent, SpeedPercent;
    }

    public static class RuneCatalog
    {
        private static readonly RuneDefinition[] items =
        {
            // VIGOR: durable health-focused set.
            new RuneDefinition("R_VIGOR_0","Ядро стойкости","VIGOR",0,90,18,0,1,0),
            new RuneDefinition("R_VIGOR_1","Гребень стойкости","VIGOR",1,100,14,0,2,0),
            new RuneDefinition("R_VIGOR_2","Страж стойкости","VIGOR",2,110,16,0,2,0),
            new RuneDefinition("R_VIGOR_3","Печать стойкости","VIGOR",3,120,20,0,1,0),
            new RuneDefinition("R_VIGOR_4","Цепь стойкости","VIGOR",4,130,18,0,2,0),
            new RuneDefinition("R_VIGOR_5","Корона стойкости","VIGOR",5,150,24,0,2,0),
            // FURY: attack-focused set.
            new RuneDefinition("R_FURY_0","Клинок ярости","FURY",0,90,0,3,0,0),
            new RuneDefinition("R_FURY_1","Гребень ярости","FURY",1,100,0,4,0,0),
            new RuneDefinition("R_FURY_2","Страж ярости","FURY",2,110,0,3,1,0),
            new RuneDefinition("R_FURY_3","Печать ярости","FURY",3,120,0,5,0,0),
            new RuneDefinition("R_FURY_4","Цепь ярости","FURY",4,130,0,4,1,0),
            new RuneDefinition("R_FURY_5","Корона ярости","FURY",5,150,0,6,0,0),
            // BASTION: defence-focused set.
            new RuneDefinition("R_BASTION_0","Клинок бастиона","BASTION",0,90,4,0,3,0),
            new RuneDefinition("R_BASTION_1","Гребень бастиона","BASTION",1,100,5,0,4,0),
            new RuneDefinition("R_BASTION_2","Страж бастиона","BASTION",2,110,5,0,4,0),
            new RuneDefinition("R_BASTION_3","Печать бастиона","BASTION",3,120,6,0,5,0),
            new RuneDefinition("R_BASTION_4","Цепь бастиона","BASTION",4,130,6,0,5,0),
            new RuneDefinition("R_BASTION_5","Корона бастиона","BASTION",5,150,8,0,6,0),
            // SWIFT: speed-focused set.
            new RuneDefinition("R_SWIFT_0","Клинок стремительности","SWIFT",0,90,0,1,0,2),
            new RuneDefinition("R_SWIFT_1","Гребень стремительности","SWIFT",1,100,0,1,0,2),
            new RuneDefinition("R_SWIFT_2","Страж стремительности","SWIFT",2,110,0,1,0,3),
            new RuneDefinition("R_SWIFT_3","Печать стремительности","SWIFT",3,120,0,2,0,2),
            new RuneDefinition("R_SWIFT_4","Цепь стремительности","SWIFT",4,130,0,1,1,3),
            new RuneDefinition("R_SWIFT_5","Корона стремительности","SWIFT",5,150,0,2,0,3)
        };

        public static IReadOnlyList<RuneDefinition> Items => items;
        public static RuneDefinition Get(string id) => Array.Find(items, x => x.Id == id);
        public static string SetTitle(string setId)
        {
            switch (setId)
            {
                case "VIGOR": return "СТОЙКОСТЬ";
                case "FURY": return "ЯРОСТЬ";
                case "BASTION": return "БАСТИОН";
                case "SWIFT": return "СТРЕМИТЕЛЬНОСТЬ";
                default: return setId ?? "";
            }
        }
        public static string StatTitle(string setId)
        {
            switch (setId)
            {
                case "VIGOR": return "ЗДР";
                case "FURY": return "АТК";
                case "BASTION": return "ЗАЩ";
                case "SWIFT": return "СКР";
                default: return "";
            }
        }
        public static RuneDefinition[] ForSlot(int slot) => items.Where(x => x.Slot == slot).ToArray();
        public static float SetBonusPercent(string setId, int pieces)
        {
            if (pieces >= 6) return .15f;
            if (pieces >= 4) return .10f;
            if (pieces >= 2) return .05f;
            return 0f;
        }
    }
}
"""
rune_path = PROJECT / "Campaign/RuneCatalog.cs"
rune_path.parent.mkdir(parents=True, exist_ok=True)
rune_path.write_text(rune_catalog, encoding="utf-8")

campaign = campaign_path.read_text(encoding="utf-8")
campaign = replace_once(campaign, "using System.IO;\n", "using System.IO;\nusing System.Linq;\n", "LINQ import for rune validation")
campaign = replace_once(
    campaign,
    "    [Serializable]\n    public sealed class CampaignSaveData",
    "    [Serializable]\n    public sealed class EquippedRuneData { public string InstanceId; public int Slot; public string RuneId; }\n\n    [Serializable]\n    public sealed class CampaignSaveData",
    "equipped rune save model",
)
campaign = replace_once(campaign, "public int SaveVersion = 4;", "public int SaveVersion = 6;", "save version")
campaign = replace_once(
    campaign,
    "        public EquippedItemData[] EquippedItems = Array.Empty<EquippedItemData>();",
    "        public EquippedItemData[] EquippedItems = Array.Empty<EquippedItemData>();\n        public EquippedRuneData[] EquippedRunes = Array.Empty<EquippedRuneData>();\n        public int[] RuneDropClaimedStages = Array.Empty<int>();",
    "six-slot rune loadout field",
)
campaign = replace_once(
    campaign,
    "            if (loaded.SaveVersion != 4) return;",
    "            if (loaded.SaveVersion == 4)\n            {\n                loaded.EquippedRunes = Array.Empty<EquippedRuneData>();\n                loaded.SaveVersion = 5;\n            }\n            if (loaded.SaveVersion == 5)\n            {\n                var previouslyCompleted = new System.Collections.Generic.List<int>();\n                for (int stage = 1; stage <= loaded.HighestCompletedStage; stage++) previouslyCompleted.Add(stage);\n                loaded.RuneDropClaimedStages = previouslyCompleted.ToArray();\n                loaded.SaveVersion = 6;\n            }\n            if (loaded.SaveVersion != 6) return;",
    "v4 to v5 save migration",
)
campaign = replace_once(
    campaign,
    "            if (loaded.EquippedItems == null) loaded.EquippedItems = Array.Empty<EquippedItemData>();",
    "            if (loaded.EquippedItems == null) loaded.EquippedItems = Array.Empty<EquippedItemData>();\n            if (loaded.EquippedRunes == null) loaded.EquippedRunes = Array.Empty<EquippedRuneData>();\n            if (loaded.RuneDropClaimedStages == null) loaded.RuneDropClaimedStages = Array.Empty<int>();",
    "rune load null guard",
)
campaign = replace_once(
    campaign,
    "(loaded.SaveVersion != 1 && loaded.SaveVersion != 2 && loaded.SaveVersion != 3 && loaded.SaveVersion != 4)",
    "(loaded.SaveVersion != 1 && loaded.SaveVersion != 2 && loaded.SaveVersion != 3 && loaded.SaveVersion != 4 && loaded.SaveVersion != 5 && loaded.SaveVersion != 6)",
    "save reader accepts v5",
)
campaign = replace_once(
    campaign,
    "            foreach (var item in EquipmentCatalog.Items)\n                if (item != null && !string.IsNullOrEmpty(item.Id)) validItems.Add(item.Id);",
    "            foreach (var item in EquipmentCatalog.Items)\n                if (item != null && !string.IsNullOrEmpty(item.Id)) validItems.Add(item.Id);\n            foreach (var rune in RuneCatalog.Items)\n                if (rune != null && !string.IsNullOrEmpty(rune.Id)) validItems.Add(rune.Id);",
    "rune inventory IDs are retained",
)
campaign = replace_once(
    campaign,
    "            data.EquippedItems = equipped.ToArray();",
    """            data.EquippedItems = equipped.ToArray();

            var equippedRunes = new System.Collections.Generic.List<EquippedRuneData>();
            var usedRuneSlots = new System.Collections.Generic.HashSet<string>();
            foreach (var entry in data.EquippedRunes ?? Array.Empty<EquippedRuneData>())
            {
                if (entry == null || string.IsNullOrEmpty(entry.InstanceId) || entry.Slot < 0 || entry.Slot >= 6) continue;
                var rune = RuneCatalog.Get(entry.RuneId);
                if (rune == null || rune.Slot != entry.Slot) continue;
                if (!CollectionRosterService.GetAll().Any(x => x.InstanceId == entry.InstanceId)) continue;
                string key = entry.InstanceId + ":" + entry.Slot;
                if (!usedRuneSlots.Add(key)) continue;
                equippedRunes.Add(entry);
            }
            data.EquippedRunes = equippedRunes.ToArray();\n\n            var claimedStages = new System.Collections.Generic.HashSet<int>();\n            foreach (int stage in data.RuneDropClaimedStages ?? Array.Empty<int>())\n                if (stage >= 1 && stage <= CampaignCatalog.StageCount) claimedStages.Add(stage);\n            data.RuneDropClaimedStages = new System.Collections.Generic.List<int>(claimedStages).ToArray();""",
    "rune loadout normalization",
)
# Include v5 in all migration paths while preserving earlier migrations.
api = """
        public static bool PurchaseRune(string runeId)
        {
            EnsureLoaded();
            var rune = RuneCatalog.Get(runeId);
            if (rune == null || current.GoldBalance < rune.Cost) return false;
            string previous = JsonUtility.ToJson(current);
            current.GoldBalance -= rune.Cost;
            ChangeInventoryQuantity(runeId, 1);
            if (Save()) return true;
            current = JsonUtility.FromJson<CampaignSaveData>(previous) ?? new CampaignSaveData();
            return false;
        }

        public static bool EquipRune(string instanceId, int slot, string runeId)
        {
            EnsureLoaded();
            if (string.IsNullOrEmpty(instanceId) || slot < 0 || slot >= 6) return false;
            if (!CollectionRosterService.GetAll().Any(x => x.InstanceId == instanceId)) return false;
            var rune = RuneCatalog.Get(runeId);
            if (rune == null || rune.Slot != slot || GetInventoryQuantity(runeId) <= 0) return false;
            var currentSlot = Array.Find(current.EquippedRunes, x => x != null && x.InstanceId == instanceId && x.Slot == slot);
            if (currentSlot != null && currentSlot.RuneId == runeId) return true;
            string previous = JsonUtility.ToJson(current);
            if (currentSlot != null) ChangeInventoryQuantity(currentSlot.RuneId, 1);
            ChangeInventoryQuantity(runeId, -1);
            if (currentSlot == null)
            {
                var list = new System.Collections.Generic.List<EquippedRuneData>(current.EquippedRunes);
                list.Add(new EquippedRuneData { InstanceId = instanceId, Slot = slot, RuneId = runeId });
                current.EquippedRunes = list.ToArray();
            }
            else currentSlot.RuneId = runeId;
            if (Save()) return true;
            current = JsonUtility.FromJson<CampaignSaveData>(previous) ?? new CampaignSaveData();
            return false;
        }

        public static bool UnequipRune(string instanceId, int slot)
        {
            EnsureLoaded();
            var currentSlot = Array.Find(current.EquippedRunes, x => x != null && x.InstanceId == instanceId && x.Slot == slot);
            if (currentSlot == null) return false;
            string previous = JsonUtility.ToJson(current);
            ChangeInventoryQuantity(currentSlot.RuneId, 1);
            current.EquippedRunes = Array.FindAll(current.EquippedRunes,
                x => x != null && !(x.InstanceId == instanceId && x.Slot == slot));
            if (Save()) return true;
            current = JsonUtility.FromJson<CampaignSaveData>(previous) ?? new CampaignSaveData();
            return false;
        }

        public static RuneDefinition[] GetEquippedRunes(string instanceId)
        {
            EnsureLoaded();
            var result = new RuneDefinition[6];
            foreach (var entry in current.EquippedRunes)
                if (entry != null && entry.InstanceId == instanceId && entry.Slot >= 0 && entry.Slot < 6)
                    result[entry.Slot] = RuneCatalog.Get(entry.RuneId);
            return result;
        }

        public static RuneStatBonuses GetRuneBonuses(string instanceId)
        {
            EnsureLoaded();
            var result = new RuneStatBonuses();
            if (string.IsNullOrEmpty(instanceId)) return result;
            var runes = GetEquippedRunes(instanceId);
            var setCounts = new System.Collections.Generic.Dictionary<string, int>();
            foreach (var rune in runes)
            {
                if (rune == null) continue;
                result.Health += rune.Health;
                result.Attack += rune.Attack;
                result.Defense += rune.Defense;
                result.Speed += rune.Speed;
                int count;
                setCounts.TryGetValue(rune.SetId, out count);
                setCounts[rune.SetId] = count + 1;
            }
            foreach (var pair in setCounts)
            {
                float bonus = RuneCatalog.SetBonusPercent(pair.Key, pair.Value);
                switch (pair.Key)
                {
                    case "VIGOR": result.HealthPercent += bonus; break;
                    case "FURY": result.AttackPercent += bonus; break;
                    case "BASTION": result.DefensePercent += bonus; break;
                    case "SWIFT": result.SpeedPercent += bonus; break;
                }
            }
            return result;
        }

        public static bool TryGrantRuneFirstClearDrops(int stageNumber, bool bossStage, out RuneDefinition[] dropped)
        {
            EnsureLoaded();
            dropped = Array.Empty<RuneDefinition>();
            if (stageNumber < 1 || stageNumber > CampaignCatalog.StageCount) return false;
            if (Array.Exists(current.RuneDropClaimedStages, x => x == stageNumber)) return true;

            int quantity = bossStage ? 2 : 1;
            var rewards = new System.Collections.Generic.List<RuneDefinition>();
            for (int i = 0; i < quantity; i++)
            {
                int slot = UnityEngine.Random.Range(0, 6);
                var candidates = RuneCatalog.ForSlot(slot);
                if (candidates.Length == 0) return false;
                rewards.Add(candidates[UnityEngine.Random.Range(0, candidates.Length)]);
            }

            string previous = JsonUtility.ToJson(current);
            foreach (var rune in rewards) ChangeInventoryQuantity(rune.Id, 1);
            var claimed = new System.Collections.Generic.List<int>(current.RuneDropClaimedStages);
            claimed.Add(stageNumber);
            current.RuneDropClaimedStages = claimed.ToArray();
            if (Save())
            {
                dropped = rewards.ToArray();
                return true;
            }
            current = JsonUtility.FromJson<CampaignSaveData>(previous) ?? new CampaignSaveData();
            return false;
        }

"""
campaign = replace_once(
    campaign,
    "        public static int GetCreatureHealthPermille(string creatureId)",
    api + "        public static int GetCreatureHealthPermille(string creatureId)",
    "rune inventory, equip, set bonus and drop APIs",
)
campaign_path.write_text(campaign, encoding="utf-8")

# Apply rune stats after existing equipment bonuses, without changing enemy scaling.
battle = battle_path.read_text(encoding="utf-8")
battle = replace_once(
    battle,
    "            EquipmentDefinition equipment = ally ? CampaignProgress.GetEquippedEquipment(spec.CreatureId ?? spec.Name) : null;\n            int maxHp = Mathf.RoundToInt(spec.Hp * growth * stageScale * (isBoss ? 2.3f : 1f)) + (equipment == null ? 0 : equipment.Health);",
    """            EquipmentDefinition equipment = ally ? CampaignProgress.GetEquippedEquipment(spec.CreatureId ?? spec.Name) : null;
            RuneStatBonuses runes = ally ? CampaignProgress.GetRuneBonuses(spec.InstanceId) : default(RuneStatBonuses);
            int maxHp = Mathf.RoundToInt((spec.Hp * growth * stageScale * (isBoss ? 2.3f : 1f) +
                (equipment == null ? 0 : equipment.Health) + runes.Health) * (1f + runes.HealthPercent));""",
    "apply equipped rune health and Vigor set bonus",
)
battle = replace_once(
    battle,
    "Attack=Mathf.RoundToInt(spec.Attack * growth * stageScale * (isBoss ? 1.45f : 1f)) + (equipment == null ? 0 : equipment.Attack),\n                Defense=Mathf.RoundToInt(spec.Defense * growth * stageScale * (isBoss ? 1.25f : 1f)) + (equipment == null ? 0 : equipment.Defense),\n                Speed=Mathf.Max(1, spec.Speed + (equipment == null ? 0 : equipment.Speed)),",
    """Attack=Mathf.RoundToInt((spec.Attack * growth * stageScale * (isBoss ? 1.45f : 1f) +
                    (equipment == null ? 0 : equipment.Attack) + runes.Attack) * (1f + runes.AttackPercent)),
                Defense=Mathf.RoundToInt((spec.Defense * growth * stageScale * (isBoss ? 1.25f : 1f) +
                    (equipment == null ? 0 : equipment.Defense) + runes.Defense) * (1f + runes.DefensePercent)),
                Speed=Mathf.Max(1, Mathf.RoundToInt((spec.Speed + (equipment == null ? 0 : equipment.Speed) +
                    runes.Speed) * (1f + runes.SpeedPercent))),""",
    "apply rune attack defense and speed set bonuses",
)
# Trigger drops only after a victory save succeeds; boss-stage drops are guaranteed.
drop_anchor = 'if (saved && firstClear) CollectionRosterService.GrantSquadExperience(currentStage.ExperienceReward);'
if battle.count(drop_anchor) != 1:
    raise SystemExit("Rune patch: first-clear reward block anchor missing or duplicated")
battle = battle.replace(
    drop_anchor,
    'if (saved && CampaignProgress.TryGrantRuneFirstClearDrops(currentStage.StageNumber, currentStage.IsBossStage, out RuneDefinition[] runeDrops)) foreach (var runeDrop in runeDrops) WriteLog("ПОЛУЧЕНА РУНА: " + runeDrop.Name + " [" + RuneCatalog.SetTitle(runeDrop.SetId) + "].");\n                    ' + drop_anchor,
    1,
)
battle_path.write_text(battle, encoding="utf-8")

# Idempotent static validation for the CI disposable copy.
checks = {
    "save version 6 migration": "public int SaveVersion = 6;" in campaign and "loaded.SaveVersion == 5" in campaign,
    "six rune slots": "public static RuneDefinition[] GetEquippedRunes" in campaign and "new RuneDefinition[6]" in campaign,
    "unique slot inventory transactions": "public static bool EquipRune" in campaign and "ChangeInventoryQuantity(runeId, -1)" in campaign,
    "2/4/6 set bonuses": "pieces >= 6" in rune_catalog and "pieces >= 4" in rune_catalog and "pieces >= 2" in rune_catalog,
    "rune stats affect combat": "CampaignProgress.GetRuneBonuses(spec.InstanceId)" in battle and "runes.AttackPercent" in battle,
    "first-clear rune rewards": "TryGrantRuneFirstClearDrops(currentStage.StageNumber, currentStage.IsBossStage" in battle and "firstClear" in battle,
}
failed = [name for name, ok in checks.items() if not ok]
if failed:
    raise SystemExit("Rune patch validation failed: " + ", ".join(failed))
print("Installed six-slot rune equipment, persistent inventory, 2/4/6 set bonuses, battle stat integration and post-victory drops.")

# Install dependent combat and progression features after rune data exists.
import runpy
runpy.run_path(str(Path(__file__).with_name("ApplyThreeSkills.py")), run_name="__main__")
runpy.run_path(str(Path(__file__).with_name("ApplyRuneUpgrades.py")), run_name="__main__")
