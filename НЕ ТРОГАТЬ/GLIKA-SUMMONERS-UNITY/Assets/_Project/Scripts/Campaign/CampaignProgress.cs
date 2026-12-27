using System;
using System.IO;
using UnityEngine;

namespace Glika.Summoners
{
    [Serializable]
    public sealed class CreatureProgressData
    {
        public string CreatureId;
        public int Experience;
    }

    [Serializable]
    public sealed class CreatureHealthData
    {
        public string CreatureId;
        public int HealthPermille;
    }

    [Serializable]
    public sealed class InventoryItemData { public string ItemId; public int Quantity; }

    [Serializable]
    public sealed class EquippedItemData { public string CreatureId; public string ItemId; }

    [Serializable]
    public sealed class CampaignSaveData
    {
        public int SaveVersion = 3;
        public int GoldBalance;
        public InventoryItemData[] Inventory = Array.Empty<InventoryItemData>();
        public EquippedItemData[] EquippedItems = Array.Empty<EquippedItemData>();
        public int HighestUnlockedStage = 1;
        public int HighestCompletedStage;
        public int TotalVictories;
        public int TotalGoldEarned;
        public int TotalExperienceEarned;
        public CreatureProgressData[] CreatureProgress = Array.Empty<CreatureProgressData>();
        public CreatureHealthData[] CreatureHealth = Array.Empty<CreatureHealthData>();
    }

    public static class CampaignProgress
    {
        private const string SaveFileName = "glika_campaign_save.json";
        private static CampaignSaveData current;
        private static System.Collections.Generic.HashSet<string> knownCreatureIds;
        public static CampaignSaveData Current { get { EnsureLoaded(); return current; } }
        public static int HighestUnlockedStage => Current.HighestUnlockedStage;
        public static int HighestCompletedStage => Current.HighestCompletedStage;
        public static int PlayerLevel => GetLevelForExperience(Current.TotalExperienceEarned);
        public static int ExperienceIntoLevel => Current.TotalExperienceEarned - GetExperienceForLevel(PlayerLevel);
        public static int ExperienceToNextLevel => GetExperienceForLevel(PlayerLevel + 1) - GetExperienceForLevel(PlayerLevel);

        public static bool IsStageUnlocked(int stageNumber)
        {
            return stageNumber >= 1 && stageNumber <= CampaignCatalog.StageCount &&
                   stageNumber <= HighestUnlockedStage;
        }

        public static bool RecordVictory(int stageNumber, int goldEarned, int experienceEarned)
        {
            return RecordVictory(stageNumber, goldEarned, experienceEarned, null, null, null);
        }

        public static bool RecordVictory(int stageNumber, int goldEarned, int experienceEarned,
            string[] creatureIds, int[] currentHp, int[] maxHp)
        {
            EnsureLoaded();
            if (stageNumber < 1 || stageNumber > CampaignCatalog.StageCount ||
                !IsStageUnlocked(stageNumber))
                return false;
            string previousJson = JsonUtility.ToJson(current);
            bool firstClear = stageNumber > current.HighestCompletedStage;
            current.HighestCompletedStage = Mathf.Max(current.HighestCompletedStage, stageNumber);
            current.HighestUnlockedStage = Mathf.Clamp(Mathf.Max(current.HighestUnlockedStage, stageNumber + 1),
                1, CampaignCatalog.StageCount);
            current.TotalVictories = SaturatingAdd(current.TotalVictories, 1);
            if (firstClear)
            {
                current.TotalGoldEarned = SaturatingAdd(current.TotalGoldEarned, goldEarned);
                current.GoldBalance = SaturatingAdd(current.GoldBalance, goldEarned);
                current.TotalExperienceEarned = SaturatingAdd(current.TotalExperienceEarned, experienceEarned);
                AwardCreatureExperience(experienceEarned, creatureIds);
            }
            UpdatePartyHealthAfterVictory(creatureIds, currentHp, maxHp);
            if (Save()) return true;

            current = JsonUtility.FromJson<CampaignSaveData>(previousJson) ?? new CampaignSaveData();
            return false;
        }

        private static void UpdatePartyHealthAfterVictory(string[] creatureIds, int[] currentHp, int[] maxHp)
        {
            if (creatureIds == null || currentHp == null || maxHp == null ||
                creatureIds.Length != currentHp.Length || creatureIds.Length != maxHp.Length) return;

            var health = new System.Collections.Generic.List<CreatureHealthData>();
            for (int i = 0; i < creatureIds.Length; i++)
            {
                if (!IsKnownCreature(creatureIds[i]) || maxHp[i] <= 0) continue;
                int recoveredHp = Mathf.Min(maxHp[i], Mathf.Max(0, currentHp[i]) + Mathf.CeilToInt(maxHp[i] * 0.25f));
                int healthPermille = Mathf.Clamp(Mathf.RoundToInt(recoveredHp * 1000f / maxHp[i]), 0, 1000);
                health.Add(new CreatureHealthData { CreatureId = creatureIds[i], HealthPermille = healthPermille });
            }
            if (health.Count > 0) current.CreatureHealth = health.ToArray();
        }

        public static void ResetProgress()
        {
            EnsureLoaded();
            string previous = JsonUtility.ToJson(current);
            current = new CampaignSaveData();
            if (Save()) return;
            current = JsonUtility.FromJson<CampaignSaveData>(previous) ?? new CampaignSaveData();
        }

        private static System.Collections.Generic.HashSet<string> GetKnownCreatureIds()
        {
            if (knownCreatureIds != null) return knownCreatureIds;
            knownCreatureIds = new System.Collections.Generic.HashSet<string>(StringComparer.Ordinal)
            {
                "IGNIS", "SHIP", "BRUM", "FROST", "VOLT"
            };
            foreach (var definition in Resources.LoadAll<CreatureDefinition>("GLIKA/Creatures"))
                if (definition != null && !string.IsNullOrEmpty(definition.CreatureId))
                    knownCreatureIds.Add(definition.CreatureId);
            return knownCreatureIds;
        }

        private static bool IsKnownCreature(string creatureId)
        {
            return !string.IsNullOrEmpty(creatureId) && GetKnownCreatureIds().Contains(creatureId);
        }

        public static void Reload() { current = null; EnsureLoaded(); }

        public static bool Save()
        {
            EnsureLoaded();
            try
            {
                string path = GetSavePath();
                string directory = Path.GetDirectoryName(path);
                if (!string.IsNullOrEmpty(directory)) Directory.CreateDirectory(directory);
                string temporaryPath = path + ".tmp";
                File.WriteAllText(temporaryPath, JsonUtility.ToJson(current, true));
                if (File.Exists(path))
                {
                    string backupPath = path + ".bak";
                    File.Copy(path, backupPath, true);
                    try
                    {
                        File.Replace(temporaryPath, path, null);
                    }
                    catch (PlatformNotSupportedException)
                    {
                        File.Copy(temporaryPath, path, true);
                        File.Delete(temporaryPath);
                    }
                    catch (IOException)
                    {
                        File.Copy(temporaryPath, path, true);
                        File.Delete(temporaryPath);
                    }
                }
                else
                {
                    File.Move(temporaryPath, path);
                }
                return true;
            }
            catch (Exception exception)
            {
                Debug.LogError("GLIKA campaign save failed: " + exception.Message);
                return false;
            }
        }

        private static void EnsureLoaded()
        {
            if (current != null) return;
            current = new CampaignSaveData();
            string path = GetSavePath();
            string backupPath = path + ".bak";
            CampaignSaveData loaded = TryReadSave(path);
            bool restoredFromBackup = false;
            if (loaded == null && File.Exists(backupPath))
            {
                loaded = TryReadSave(backupPath);
                restoredFromBackup = loaded != null;
            }
            if (loaded == null) return;

            if (loaded.SaveVersion == 1)
            {
                loaded.GoldBalance = Mathf.Max(0, loaded.TotalGoldEarned);
                loaded.SaveVersion = 2;
            }
            if (loaded.SaveVersion == 2)
            {
                loaded.CreatureHealth = Array.Empty<CreatureHealthData>();
                loaded.SaveVersion = 3;
            }
            if (loaded.SaveVersion != 3) return;
            if (loaded.Inventory == null) loaded.Inventory = Array.Empty<InventoryItemData>();
            if (loaded.EquippedItems == null) loaded.EquippedItems = Array.Empty<EquippedItemData>();
            if (loaded.CreatureHealth == null) loaded.CreatureHealth = Array.Empty<CreatureHealthData>();
            loaded.HighestUnlockedStage = Mathf.Clamp(loaded.HighestUnlockedStage, 1, CampaignCatalog.StageCount);
            loaded.HighestCompletedStage = Mathf.Clamp(loaded.HighestCompletedStage, 0, CampaignCatalog.StageCount);
            loaded.TotalVictories = Mathf.Max(0, loaded.TotalVictories);
            loaded.TotalGoldEarned = Mathf.Max(0, loaded.TotalGoldEarned);
            loaded.GoldBalance = Mathf.Max(0, loaded.GoldBalance);
            loaded.TotalExperienceEarned = Mathf.Max(0, loaded.TotalExperienceEarned);
            NormalizeSaveData(loaded);
            current = loaded;
            if (restoredFromBackup)
            {
                try { File.Copy(backupPath, path, true); }
                catch (Exception exception) { Debug.LogWarning("GLIKA save backup recovered in memory but could not replace the damaged primary save: " + exception.Message); }
            }
        }

        private static void NormalizeSaveData(CampaignSaveData data)
        {
            // Keep only known content IDs and merge duplicate inventory rows without losing quantity.
            var validItems = new System.Collections.Generic.HashSet<string>();
            foreach (var item in EquipmentCatalog.Items)
                if (item != null && !string.IsNullOrEmpty(item.Id)) validItems.Add(item.Id);

            var quantities = new System.Collections.Generic.Dictionary<string, long>();
            foreach (var entry in data.Inventory ?? Array.Empty<InventoryItemData>())
            {
                if (entry == null || string.IsNullOrEmpty(entry.ItemId) ||
                    !validItems.Contains(entry.ItemId) || entry.Quantity <= 0) continue;
                long currentQuantity;
                quantities.TryGetValue(entry.ItemId, out currentQuantity);
                quantities[entry.ItemId] = Math.Min(int.MaxValue, currentQuantity + entry.Quantity);
            }

            var equipped = new System.Collections.Generic.List<EquippedItemData>();
            var usedCreatures = new System.Collections.Generic.HashSet<string>();
            var usedItems = new System.Collections.Generic.HashSet<string>();
            var validCreatures = GetKnownCreatureIds();
            foreach (var entry in data.EquippedItems ?? Array.Empty<EquippedItemData>())
            {
                if (entry == null || string.IsNullOrEmpty(entry.CreatureId) ||
                    string.IsNullOrEmpty(entry.ItemId) ||
                    !validCreatures.Contains(entry.CreatureId) || !validItems.Contains(entry.ItemId) ||
                    usedCreatures.Contains(entry.CreatureId) || usedItems.Contains(entry.ItemId)) continue;
                usedCreatures.Add(entry.CreatureId);
                usedItems.Add(entry.ItemId);
                equipped.Add(entry);
            }

            var inventory = new System.Collections.Generic.List<InventoryItemData>();
            foreach (var pair in quantities)
                inventory.Add(new InventoryItemData { ItemId = pair.Key, Quantity = (int)pair.Value });
            data.Inventory = inventory.ToArray();
            data.EquippedItems = equipped.ToArray();

            var creatureExperience = new System.Collections.Generic.Dictionary<string, long>();
            foreach (var entry in data.CreatureProgress ?? Array.Empty<CreatureProgressData>())
            {
                if (entry == null || string.IsNullOrEmpty(entry.CreatureId) ||
                    !validCreatures.Contains(entry.CreatureId) || entry.Experience < 0) continue;
                long currentExperience;
                creatureExperience.TryGetValue(entry.CreatureId, out currentExperience);
                creatureExperience[entry.CreatureId] = Math.Min(int.MaxValue, currentExperience + entry.Experience);
            }
            var progress = new System.Collections.Generic.List<CreatureProgressData>();
            foreach (var pair in creatureExperience)
                progress.Add(new CreatureProgressData { CreatureId = pair.Key, Experience = (int)pair.Value });
            data.CreatureProgress = progress.ToArray();

            var savedHealth = new System.Collections.Generic.List<CreatureHealthData>();
            var usedHealth = new System.Collections.Generic.HashSet<string>();
            foreach (var entry in data.CreatureHealth ?? Array.Empty<CreatureHealthData>())
            {
                if (entry == null || !validCreatures.Contains(entry.CreatureId) || usedHealth.Contains(entry.CreatureId)) continue;
                entry.HealthPermille = Mathf.Clamp(entry.HealthPermille, 0, 1000);
                usedHealth.Add(entry.CreatureId);
                savedHealth.Add(entry);
            }
            data.CreatureHealth = savedHealth.ToArray();
        }

        private static CampaignSaveData TryReadSave(string path)
        {
            try
            {
                if (!File.Exists(path)) return null;
                var loaded = JsonUtility.FromJson<CampaignSaveData>(File.ReadAllText(path));
                if (loaded == null || (loaded.SaveVersion != 1 && loaded.SaveVersion != 2 && loaded.SaveVersion != 3))
                    return null;
                return loaded;
            }
            catch (Exception exception)
            {
                Debug.LogWarning("GLIKA campaign save could not be read: " + exception.Message);
                return null;
            }
        }

        public static int GetInventoryQuantity(string itemId)
        {
            EnsureLoaded();
            var entry = Array.Find(current.Inventory, x => x != null && x.ItemId == itemId);
            return entry == null ? 0 : Mathf.Max(0, entry.Quantity);
        }

        public static bool PurchaseEquipment(string itemId)
        {
            EnsureLoaded();
            var item = EquipmentCatalog.Get(itemId);
            if (item == null || current.GoldBalance < item.Cost) return false;
            string previous = JsonUtility.ToJson(current);
            current.GoldBalance -= item.Cost;
            var entry = Array.Find(current.Inventory, x => x != null && x.ItemId == itemId);
            if (entry == null)
            {
                var list = new System.Collections.Generic.List<InventoryItemData>(current.Inventory);
                list.Add(new InventoryItemData { ItemId = itemId, Quantity = 1 });
                current.Inventory = list.ToArray();
            }
            else entry.Quantity++;
            if (Save()) return true;
            current = JsonUtility.FromJson<CampaignSaveData>(previous) ?? new CampaignSaveData();
            return false;
        }

        public static bool EquipEquipment(string creatureId, string itemId)
        {
            EnsureLoaded();
            if (!IsKnownCreature(creatureId) || EquipmentCatalog.Get(itemId) == null) return false;
            var alreadyEquipped = Array.Find(current.EquippedItems, x => x != null && x.CreatureId == creatureId);
            if (alreadyEquipped != null && alreadyEquipped.ItemId == itemId) return true;
            var otherOwner = Array.Find(current.EquippedItems, x => x != null && x.CreatureId != creatureId && x.ItemId == itemId);
            if (otherOwner != null || GetInventoryQuantity(itemId) <= 0) return false;

            string previous = JsonUtility.ToJson(current);
            if (alreadyEquipped != null) ChangeInventoryQuantity(alreadyEquipped.ItemId, 1);
            ChangeInventoryQuantity(itemId, -1);
            if (alreadyEquipped == null)
            {
                var list = new System.Collections.Generic.List<EquippedItemData>(current.EquippedItems);
                list.Add(new EquippedItemData { CreatureId = creatureId, ItemId = itemId });
                current.EquippedItems = list.ToArray();
            }
            else alreadyEquipped.ItemId = itemId;
            if (Save()) return true;
            current = JsonUtility.FromJson<CampaignSaveData>(previous) ?? new CampaignSaveData();
            return false;
        }

        private static void ChangeInventoryQuantity(string itemId, int delta)
        {
            var entry = Array.Find(current.Inventory, x => x != null && x.ItemId == itemId);
            if (entry == null && delta > 0)
            {
                var list = new System.Collections.Generic.List<InventoryItemData>(current.Inventory);
                list.Add(new InventoryItemData { ItemId = itemId, Quantity = delta });
                current.Inventory = list.ToArray();
            }
            else if (entry != null) entry.Quantity = Mathf.Max(0, entry.Quantity + delta);
        }

        public static EquipmentDefinition GetEquippedEquipment(string creatureId)
        {
            EnsureLoaded();
            var entry = Array.Find(current.EquippedItems, x => x != null && x.CreatureId == creatureId);
            return entry == null ? null : EquipmentCatalog.Get(entry.ItemId);
        }

        public static int GetCreatureHealthPermille(string creatureId)
        {
            EnsureLoaded();
            if (string.IsNullOrEmpty(creatureId)) return 1000;
            var entry = Array.Find(current.CreatureHealth, x => x != null && x.CreatureId == creatureId);
            return entry == null ? 1000 : Mathf.Clamp(entry.HealthPermille, 0, 1000);
        }

        public static int GetCreatureExperience(string creatureId)
        {
            EnsureLoaded();
            if (string.IsNullOrEmpty(creatureId)) return 0;
            var entry = Array.Find(current.CreatureProgress, x => x != null && x.CreatureId == creatureId);
            return entry == null ? 0 : Mathf.Max(0, entry.Experience);
        }

        public static int GetCreatureLevel(string creatureId)
        {
            EnsureLoaded();
            if (string.IsNullOrEmpty(creatureId)) return 1;
            var entry = Array.Find(current.CreatureProgress, x => x != null && x.CreatureId == creatureId);
            return entry == null ? 1 : GetLevelForExperience(entry.Experience);
        }

        private static int SaturatingAdd(int currentValue, int increment)
        {
            long total = (long)Mathf.Max(0, currentValue) + Math.Max(0, increment);
            return total >= int.MaxValue ? int.MaxValue : (int)total;
        }

        private static void AwardCreatureExperience(int amount, string[] participatingCreatureIds)
        {
            if (amount <= 0) return;
            // Legacy callers without a party snapshot retain the original starter-roster reward.
            string[] ids = participatingCreatureIds == null || participatingCreatureIds.Length == 0
                ? new[] { "IGNIS", "SHIP", "BRUM", "FROST", "VOLT" }
                : participatingCreatureIds;
            var awarded = new System.Collections.Generic.HashSet<string>(StringComparer.Ordinal);
            foreach (string id in ids)
            {
                if (!IsKnownCreature(id) || !awarded.Add(id)) continue;
                var entry = Array.Find(current.CreatureProgress, x => x != null && x.CreatureId == id);
                if (entry == null)
                {
                    var list = new System.Collections.Generic.List<CreatureProgressData>(current.CreatureProgress);
                    entry = new CreatureProgressData { CreatureId = id, Experience = 0 };
                    list.Add(entry);
                    current.CreatureProgress = list.ToArray();
                }
                entry.Experience = SaturatingAdd(entry.Experience, amount);
            }
        }

        // Level 1 starts at zero XP; each level requires a gradually larger total.
        public static int GetExperienceForLevel(int level)
        {
            level = Mathf.Max(1, level);
            return 100 * (level - 1) + 25 * (level - 1) * (level - 2);
        }

        private static int GetLevelForExperience(int totalExperience)
        {
            int level = 1;
            while (level < 100 && totalExperience >= GetExperienceForLevel(level + 1)) level++;
            return level;
        }

        private static string GetSavePath()
        {
            return Path.Combine(Application.persistentDataPath, SaveFileName);
        }
    }
}
