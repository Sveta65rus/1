using System;
using System.IO;
using System.Linq;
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
    public sealed class OwnedCreatureData
    {
        public string CreatureId;
        public string Rarity;
        public long AcquiredUtcTicks;
    }

    [Serializable]
    public sealed class InventoryItemData { public string ItemId; public int Quantity; }

    [Serializable]
    public sealed class EquippedItemData { public string CreatureId; public string ItemId; }

    [Serializable]
    public sealed class RuneLevelData { public string RuneId; public int Level; }

    [Serializable]
    public sealed class EquippedRuneData { public string InstanceId; public int Slot; public string RuneId; }

    [Serializable]
    public sealed class CampaignSaveData
    {
        public int SaveVersion = 6;
        public int GoldBalance;
        public InventoryItemData[] Inventory = Array.Empty<InventoryItemData>();
        public EquippedItemData[] EquippedItems = Array.Empty<EquippedItemData>();
        public EquippedRuneData[] EquippedRunes = Array.Empty<EquippedRuneData>();
        public RuneLevelData[] RuneLevels = Array.Empty<RuneLevelData>();
        public int[] RuneDropClaimedStages = Array.Empty<int>();
        public int HighestUnlockedStage = 1;
        public int HighestCompletedStage;
        public int TotalVictories;
        public int TotalGoldEarned;
        public int TotalExperienceEarned;
        public CreatureProgressData[] CreatureProgress = Array.Empty<CreatureProgressData>();
        public CreatureHealthData[] CreatureHealth = Array.Empty<CreatureHealthData>();
        public OwnedCreatureData[] OwnedCreatures = Array.Empty<OwnedCreatureData>();
        public bool StarterRareRewardClaimed;
    }

    public static class CampaignProgress
    {
        private const string SaveFileName = "glika_campaign_save.json";
        private static CampaignSaveData current;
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
                AwardCreatureExperience(experienceEarned);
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

        private static bool IsKnownCreature(string creatureId)
        {
            if (!string.IsNullOrEmpty(creatureId) && creatureId.StartsWith("GLK-", StringComparison.Ordinal))
                return SummonService.TryGetCreatureStats(creatureId, out int hp, out int attack, out int defense, out int speed, out string element);
            switch (creatureId)
            {
                case "IGNIS":
                case "SHIP":
                case "BRUM":
                case "FROST":
                case "VOLT":
                    return true;
                default:
                    return false;
            }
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
            if (loaded.SaveVersion == 3)
            {
                loaded.OwnedCreatures = Array.Empty<OwnedCreatureData>();
                loaded.StarterRareRewardClaimed = false;
                loaded.SaveVersion = 4;
            }
            if (loaded.SaveVersion == 4)
            {
                loaded.EquippedRunes = Array.Empty<EquippedRuneData>();
                loaded.SaveVersion = 5;
            }
            if (loaded.SaveVersion == 5)
            {
                var previouslyCompleted = new System.Collections.Generic.List<int>();
                for (int stage = 1; stage <= loaded.HighestCompletedStage; stage++) previouslyCompleted.Add(stage);
                loaded.RuneDropClaimedStages = previouslyCompleted.ToArray();
                loaded.SaveVersion = 6;
            }
            if (loaded.SaveVersion != 6) return;
            if (loaded.Inventory == null) loaded.Inventory = Array.Empty<InventoryItemData>();
            if (loaded.EquippedItems == null) loaded.EquippedItems = Array.Empty<EquippedItemData>();
            if (loaded.EquippedRunes == null) loaded.EquippedRunes = Array.Empty<EquippedRuneData>();
            if (loaded.RuneDropClaimedStages == null) loaded.RuneDropClaimedStages = Array.Empty<int>();
            if (loaded.CreatureHealth == null) loaded.CreatureHealth = Array.Empty<CreatureHealthData>();
            if (loaded.OwnedCreatures == null) loaded.OwnedCreatures = Array.Empty<OwnedCreatureData>();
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
            foreach (var rune in RuneCatalog.Items)
                if (rune != null && !string.IsNullOrEmpty(rune.Id)) validItems.Add(rune.Id);
            validItems.Add("BASIC_SUMMON_SCROLL");
            validItems.Add("RARE_SUMMON_SCROLL");
            validItems.Add("LEGENDARY_SUMMON_SCROLL");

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

            foreach (var entry in data.EquippedItems ?? Array.Empty<EquippedItemData>())
            {
                if (entry == null || string.IsNullOrEmpty(entry.CreatureId) ||
                    string.IsNullOrEmpty(entry.ItemId) ||
                    !IsKnownCreature(entry.CreatureId) || !validItems.Contains(entry.ItemId) ||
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
            data.EquippedRunes = equippedRunes.ToArray();

            var claimedStages = new System.Collections.Generic.HashSet<int>();
            foreach (int stage in data.RuneDropClaimedStages ?? Array.Empty<int>())
                if (stage >= 1 && stage <= CampaignCatalog.StageCount) claimedStages.Add(stage);
            data.RuneDropClaimedStages = new System.Collections.Generic.List<int>(claimedStages).ToArray();

            var creatureExperience = new System.Collections.Generic.Dictionary<string, long>();
            foreach (var entry in data.CreatureProgress ?? Array.Empty<CreatureProgressData>())
            {
                if (entry == null || string.IsNullOrEmpty(entry.CreatureId) ||
                    !IsKnownCreature(entry.CreatureId) || entry.Experience < 0) continue;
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
                if (entry == null || !IsKnownCreature(entry.CreatureId) || usedHealth.Contains(entry.CreatureId)) continue;
                entry.HealthPermille = Mathf.Clamp(entry.HealthPermille, 0, 1000);
                usedHealth.Add(entry.CreatureId);
                savedHealth.Add(entry);
            }
            data.CreatureHealth = savedHealth.ToArray();

            var owned = new System.Collections.Generic.List<OwnedCreatureData>();
            var ownedIds = new System.Collections.Generic.HashSet<string>();
            foreach (var entry in data.OwnedCreatures ?? Array.Empty<OwnedCreatureData>())
            {
                if (entry == null || string.IsNullOrEmpty(entry.CreatureId) || !entry.CreatureId.StartsWith("GLK-", StringComparison.Ordinal) || entry.CreatureId.Length > 40 || ownedIds.Contains(entry.CreatureId)) continue;
                ownedIds.Add(entry.CreatureId);
                owned.Add(entry);
            }
            data.OwnedCreatures = owned.ToArray();
        }

        private static CampaignSaveData TryReadSave(string path)
        {
            try
            {
                if (!File.Exists(path)) return null;
                var loaded = JsonUtility.FromJson<CampaignSaveData>(File.ReadAllText(path));
                if (loaded == null || (loaded.SaveVersion != 1 && loaded.SaveVersion != 2 && loaded.SaveVersion != 3 && loaded.SaveVersion != 4 && loaded.SaveVersion != 5 && loaded.SaveVersion != 6))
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
            if (rune == null || rune.Slot != slot) return false;
            var currentSlot = Array.Find(current.EquippedRunes, x => x != null && x.InstanceId == instanceId && x.Slot == slot);
            // Re-equipping the rune already in this slot is a successful no-op;
            // its inventory quantity is correctly zero while it is equipped.
            if (currentSlot != null && currentSlot.RuneId == runeId) return true;
            if (GetInventoryQuantity(runeId) <= 0) return false;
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

        public const int MaxRuneLevel = 15;

        public static int GetRuneLevel(string runeId)
        {
            var entry = Array.Find(Current.RuneLevels ?? Array.Empty<RuneLevelData>(), x => x != null && x.RuneId == runeId);
            return entry == null ? 0 : Mathf.Clamp(entry.Level, 0, MaxRuneLevel);
        }

        public static float GetRuneMultiplier(string runeId) => 1f + GetRuneLevel(runeId) * .1f;

        public static int GetRuneUpgradeCost(string runeId) => 100 * (GetRuneLevel(runeId) + 1);

        public static bool UpgradeRune(string runeId)
        {
            var current = Current;
            int level = GetRuneLevel(runeId);
            int cost = GetRuneUpgradeCost(runeId);
            if (RuneCatalog.Get(runeId) == null || level >= MaxRuneLevel || current.GoldBalance < cost) return false;
            var before = current.RuneLevels ?? Array.Empty<RuneLevelData>();
            var list = new System.Collections.Generic.List<RuneLevelData>();
            foreach (var x in before) if (x != null && x.RuneId != runeId) list.Add(x);
            list.Add(new RuneLevelData { RuneId = runeId, Level = level + 1 });
            current.GoldBalance -= cost;
            current.RuneLevels = list.ToArray();
            if (Save()) return true;
            current.GoldBalance += cost;
            current.RuneLevels = before;
            return false;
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
                result.Health += Mathf.RoundToInt(rune.Health * GetRuneMultiplier(rune.Id));
                result.Attack += Mathf.RoundToInt(rune.Attack * GetRuneMultiplier(rune.Id));
                result.Defense += Mathf.RoundToInt(rune.Defense * GetRuneMultiplier(rune.Id));
                result.Speed += Mathf.RoundToInt(rune.Speed * GetRuneMultiplier(rune.Id));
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


        public static bool GrantBasicSummonScroll(int quantity = 1) { return GrantSummonScroll("BASIC", quantity); }
        public static bool TryConsumeBasicSummonScroll() { return TryConsumeSummonScroll("BASIC"); }
        public static bool GrantSummonScroll(string id, int quantity = 1)
        {
            EnsureLoaded();
            if (!IsSupportedSummonScroll(id) || quantity <= 0) return false;
            string previous = JsonUtility.ToJson(current);
            ChangeInventoryQuantity(id + "_SUMMON_SCROLL", quantity);
            if (Save()) return true;
            current = JsonUtility.FromJson<CampaignSaveData>(previous) ?? new CampaignSaveData(); return false;
        }
        public static bool TryConsumeSummonScroll(string id)
        {
            EnsureLoaded();
            if (!IsSupportedSummonScroll(id)) return false;
            string itemId = id + "_SUMMON_SCROLL";
            if (GetInventoryQuantity(itemId) <= 0) return false;
            string previous = JsonUtility.ToJson(current);
            ChangeInventoryQuantity(itemId, -1);
            if (Save()) return true;
            current = JsonUtility.FromJson<CampaignSaveData>(previous) ?? new CampaignSaveData(); return false;
        }
        private static bool IsSupportedSummonScroll(string id) { return id == "BASIC" || id == "RARE" || id == "LEGENDARY"; }

        public static bool HasOwnedCreature(string creatureId)
        {
            EnsureLoaded();
            return !string.IsNullOrEmpty(creatureId) &&
                Array.Exists(current.OwnedCreatures ?? Array.Empty<OwnedCreatureData>(),
                    entry => entry != null && entry.CreatureId == creatureId);
        }

        public static string[] GetOwnedCreatureIds()
        {
            EnsureLoaded();
            var ids = new System.Collections.Generic.List<string>();
            foreach (var entry in current.OwnedCreatures ?? Array.Empty<OwnedCreatureData>())
                if (entry != null && !string.IsNullOrEmpty(entry.CreatureId)) ids.Add(entry.CreatureId);
            return ids.ToArray();
        }

        public static bool TryGrantStarterRare(string creatureId, string rarity, string rewardId = null)
        {
            EnsureLoaded();
            if (current.StarterRareRewardClaimed || string.IsNullOrEmpty(creatureId)) return false;
            if (rarity != "Rare" && rarity != "Epic" && rarity != "Legendary") return false;
            if (!creatureId.StartsWith("GLK-", StringComparison.Ordinal)) return false;
            bool granted = CollectionRosterService.TryAddSummon(creatureId, rarity, true,
                string.IsNullOrEmpty(rewardId) ? Guid.NewGuid().ToString("N") : rewardId);
            if (granted) current.StarterRareRewardClaimed = true;
            return granted;
        }

        public static bool TryGrantSummonReward(string creatureId, string rarity, string rewardId = null)
        {
            EnsureLoaded();
            if (string.IsNullOrEmpty(creatureId) || string.IsNullOrEmpty(rarity) ||
                !creatureId.StartsWith("GLK-", StringComparison.Ordinal)) return false;
            return CollectionRosterService.TryAddSummon(creatureId, rarity, false,
                string.IsNullOrEmpty(rewardId) ? Guid.NewGuid().ToString("N") : rewardId);
        }

        private static int SaturatingAdd(int currentValue, int increment)
        {
            long total = (long)Mathf.Max(0, currentValue) + Math.Max(0, increment);
            return total >= int.MaxValue ? int.MaxValue : (int)total;
        }

        private static void AwardCreatureExperience(int amount)
        {
            if (amount <= 0) return;
            string[] roster = { "IGNIS", "SHIP", "BRUM", "FROST", "VOLT" };
            foreach (string id in roster)
            {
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
