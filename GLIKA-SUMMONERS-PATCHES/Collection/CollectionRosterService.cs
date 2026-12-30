using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEngine;

namespace Glika.Summoners
{
    [Serializable]
    public sealed class CollectionCreatureInstance
    {
        public string InstanceId;
        public string CreatureId;
        public string Rarity;
        public long AcquiredUtcTicks;
        public bool IsFavorite;
        public bool IsNew;
        public int Level = 1;
        public int Stars = 1;
        public int Experience;
        public bool HasHealthSnapshot;
        public int HealthPermille = 1000;
    }

    [Serializable]
    internal sealed class CollectionSaveData
    {
        public int SaveVersion = 2;
        public int Shards;
        public bool StarterRewardClaimed;
        public bool LegacyCampaignImported;
        public CollectionCreatureInstance[] Creatures = Array.Empty<CollectionCreatureInstance>();
        public string[] ClaimedRewardIds = Array.Empty<string>();
        public string[] SquadSlots = Array.Empty<string>();
        public string FilterRarity = "";
        public string FilterClass = "";
        public bool FavoritesOnly;
        public bool NewOnly;
        public bool DuplicatesOnly;
        public int SortMode;
    }

    public enum CollectionSort
    {
        AcquiredNewest, AcquiredOldest, Name, Rarity, Copies, Level, Power
    }

    public static class CollectionRosterService
    {
        public const int SquadCapacity = 5;
        private const string SaveName = "glika_collection_roster.json";
        private static CollectionSaveData data;
        private static bool saveBlocked;

        public static bool StarterRewardClaimed { get { EnsureLoaded(); return data.StarterRewardClaimed; } }
        public static int Shards { get { EnsureLoaded(); return data.Shards; } }
        public static int Count { get { EnsureLoaded(); return data.Creatures.Length; } }

        public const int MaxStars = 10;
        public static int GetUpgradeCost(string instanceId)
        {
            EnsureLoaded();
            var entry = data.Creatures.FirstOrDefault(x => x.InstanceId == instanceId);
            return entry == null ? 0 : UpgradeCost(entry.Rarity, entry.Stars);
        }

        public static bool TryUpgrade(string instanceId, out string error)
        {
            EnsureLoaded();
            error = null;
            var entry = data.Creatures.FirstOrDefault(x => x.InstanceId == instanceId);
            if (entry == null) { error = "Боец не найден."; return false; }
            if (entry.Stars >= MaxStars) { error = "Достигнут максимальный уровень звёздности."; return false; }
            int cost = UpgradeCost(entry.Rarity, entry.Stars);
            if (cost <= 0) { error = "Не удалось рассчитать стоимость улучшения."; return false; }
            if (data.Shards < cost) { error = "Недостаточно осколков: нужно " + cost + ", есть " + data.Shards + "."; return false; }
            string previous = JsonUtility.ToJson(data);
            data.Shards -= cost;
            entry.Stars++;
            if (!Save()) { Restore(previous); error = "Не удалось сохранить улучшение; осколки возвращены."; return false; }
            return true;
        }

        // Combat integration: apply this multiplier to base HP/ATK/DEF after loading the owned instance.
        public static float GetStarStatMultiplier(string instanceId)
        {
            EnsureLoaded();
            var entry = data.Creatures.FirstOrDefault(x => x.InstanceId == instanceId);
            return entry == null ? 1f : 1f + (Mathf.Clamp(entry.Stars, 1, MaxStars) - 1) * 0.04f;
        }

        public static void GetViewSettings(out string rarity, out string className, out bool favorites, out bool newOnly, out bool duplicates, out CollectionSort sort)
        {
            EnsureLoaded();
            rarity=data.FilterRarity ?? string.Empty; className=data.FilterClass ?? string.Empty;
            favorites=data.FavoritesOnly; newOnly=data.NewOnly; duplicates=data.DuplicatesOnly;
            int mode=Math.Max(0,Math.Min(Enum.GetValues(typeof(CollectionSort)).Length-1,data.SortMode));
            sort=(CollectionSort)mode;
        }

        public static bool SetViewSettings(string rarity, string className, bool favorites, bool newOnly, bool duplicates, CollectionSort sort)
        {
            EnsureLoaded();
            string previous=JsonUtility.ToJson(data);
            data.FilterRarity=rarity ?? string.Empty; data.FilterClass=className ?? string.Empty;
            data.FavoritesOnly=favorites; data.NewOnly=newOnly; data.DuplicatesOnly=duplicates;
            data.SortMode=(int)sort;
            return SaveOrRestore(previous);
        }

        public static CollectionCreatureInstance[] GetAll()
        {
            EnsureLoaded();
            return data.Creatures.Select(Clone).ToArray();
        }

        public static int GetHealthPermille(string instanceId)
        {
            EnsureLoaded();
            var entry = data.Creatures.FirstOrDefault(x => x.InstanceId == instanceId);
            if (entry == null || !entry.HasHealthSnapshot) return 1000;
            return Mathf.Clamp(entry.HealthPermille, 0, 1000);
        }

        public static bool SaveSquadHealth(string[] instanceIds, int[] currentHp, int[] maxHp)
        {
            EnsureLoaded();
            if (instanceIds == null || currentHp == null || maxHp == null ||
                instanceIds.Length != currentHp.Length || instanceIds.Length != maxHp.Length) return false;

            string previous = JsonUtility.ToJson(data);
            bool changed = false;
            for (int i = 0; i < instanceIds.Length; i++)
            {
                if (string.IsNullOrEmpty(instanceIds[i])) continue;
                var entry = data.Creatures.FirstOrDefault(x => x.InstanceId == instanceIds[i]);
                if (entry == null) continue;
                int safeMax = Math.Max(1, maxHp[i]);
                int permille = Mathf.Clamp(Mathf.RoundToInt((float)Mathf.Clamp(currentHp[i], 0, safeMax) / safeMax * 1000f), 0, 1000);
                if (!entry.HasHealthSnapshot || entry.HealthPermille != permille)
                {
                    entry.HasHealthSnapshot = true;
                    entry.HealthPermille = permille;
                    changed = true;
                }
            }
            return !changed || SaveOrRestore(previous);
        }

        public static CollectionCreatureInstance[] GetFiltered(string rarity, string className,
            bool favoritesOnly, CollectionSort sort, bool newOnly = false, bool duplicatesOnly = false)
        {
            EnsureLoaded();
            IEnumerable<CollectionCreatureInstance> query = data.Creatures;
            if (!string.IsNullOrEmpty(rarity))
                query = query.Where(x => string.Equals(x.Rarity, rarity, StringComparison.OrdinalIgnoreCase));
            if (!string.IsNullOrEmpty(className))
                query = query.Where(x => string.Equals(SummonService.GetCreatureClass(x.CreatureId), className, StringComparison.OrdinalIgnoreCase));
            if (favoritesOnly) query = query.Where(x => x.IsFavorite);
            if (newOnly) query = query.Where(x => x.IsNew);
            if (duplicatesOnly) query = query.Where(x => data.Creatures.Count(y => y.CreatureId == x.CreatureId) > 1);
            // Class filtering is resolved against the summon catalog by the presentation layer.
            switch (sort)
            {
                case CollectionSort.AcquiredOldest: query = query.OrderBy(x => x.AcquiredUtcTicks); break;
                case CollectionSort.Rarity: query = query.OrderByDescending(x => RarityRank(x.Rarity)); break;
                case CollectionSort.Copies:
                    query = query.OrderByDescending(x => data.Creatures.Count(y => y.CreatureId == x.CreatureId)); break;
                case CollectionSort.Level: query = query.OrderByDescending(x => x.Level).ThenByDescending(x => x.Experience); break;
                case CollectionSort.Power: query = query.OrderByDescending(x => SummonService.GetCreaturePower(x.CreatureId)); break;
                case CollectionSort.Name: query = query.OrderBy(x => SummonService.GetCreatureName(x.CreatureId), StringComparer.OrdinalIgnoreCase); break;
                default: query = query.OrderByDescending(x => x.AcquiredUtcTicks); break;
            }
            return query.Select(Clone).ToArray();
        }

        public static int GetCopyCount(string creatureId)
        {
            EnsureLoaded();
            return data.Creatures.Count(x => x.CreatureId == creatureId);
        }

        public static int GetExperienceToNextLevel(string instanceId)
        {
            EnsureLoaded();
            var entry = data.Creatures.FirstOrDefault(x => x.InstanceId == instanceId);
            return entry == null ? 0 : Math.Max(0, Math.Max(1, entry.Level) * 100 - Math.Max(0, entry.Experience));
        }

        public static bool GrantExperience(string instanceId, int amount)
        {
            EnsureLoaded();
            if (string.IsNullOrEmpty(instanceId) || amount <= 0) return false;
            string previous = JsonUtility.ToJson(data);
            var entry = data.Creatures.FirstOrDefault(x => x.InstanceId == instanceId);
            if (entry == null) return false;
            long total = (long)Math.Max(0, entry.Experience) + amount;
            entry.Experience = total >= int.MaxValue ? int.MaxValue : (int)total;
            while (entry.Level < 99 && entry.Experience >= entry.Level * 100) entry.Level++;
            return SaveOrRestore(previous);
        }

        public static bool GrantSquadExperience(int amount)
        {
            EnsureLoaded();
            if (amount <= 0) return false;
            string previous = JsonUtility.ToJson(data);
            bool changed = false;
            var squadIds = new HashSet<string>(data.SquadSlots.Where(x => !string.IsNullOrEmpty(x)));
            foreach (var entry in data.Creatures)
            {
                if (entry == null || !squadIds.Contains(entry.InstanceId)) continue;
                long total = (long)Math.Max(0, entry.Experience) + amount;
                entry.Experience = total >= int.MaxValue ? int.MaxValue : (int)total;
                while (entry.Level < 99 && entry.Experience >= entry.Level * 100) entry.Level++;
                changed = true;
            }
            return changed && SaveOrRestore(previous);
        }

        public static bool SetFavorite(string instanceId, bool favorite)
        {
            EnsureLoaded();
            var entry = data.Creatures.FirstOrDefault(x => x.InstanceId == instanceId);
            if (entry == null) return false;
            string previous = JsonUtility.ToJson(data);
            entry.IsFavorite = favorite;
            return SaveOrRestore(previous);
        }

        public static bool MarkViewed(string instanceId)
        {
            EnsureLoaded();
            var entry = data.Creatures.FirstOrDefault(x => x.InstanceId == instanceId);
            if (entry == null) return false;
            string previous = JsonUtility.ToJson(data);
            entry.IsNew = false;
            return SaveOrRestore(previous);
        }

        public static bool TryAddSummon(string creatureId, string rarity, bool starter, string rewardId)
        {
            EnsureLoaded();
            if (string.IsNullOrEmpty(creatureId) || !creatureId.StartsWith("GLK-", StringComparison.Ordinal) ||
                string.IsNullOrEmpty(rewardId) || data.ClaimedRewardIds.Contains(rewardId)) return false;
            if (starter && data.StarterRewardClaimed) return false;
            if (!IsValidRarity(rarity)) return false;

            string previous = JsonUtility.ToJson(data);
            bool duplicate = data.Creatures.Any(x => x.CreatureId == creatureId);
            var creatures = new List<CollectionCreatureInstance>(data.Creatures);
            creatures.Add(new CollectionCreatureInstance {
                InstanceId = Guid.NewGuid().ToString("N"),
                CreatureId = creatureId,
                Rarity = rarity,
                AcquiredUtcTicks = DateTime.UtcNow.Ticks,
                IsNew = true,
                Level = 1,
                Experience = 0
            });
            var claims = new List<string>(data.ClaimedRewardIds);
            claims.Add(rewardId);
            data.Creatures = creatures.ToArray();
            data.ClaimedRewardIds = claims.ToArray();
            if (starter) data.StarterRewardClaimed = true;
            // Keep the duplicate and grant shards as an additional reward.
            if (duplicate) data.Shards = SaturatingAdd(data.Shards, ShardsFor(rarity));
            if (Save()) return true;
            Restore(previous);
            return false;
        }

        public static string[] GetSquad()
        {
            EnsureLoaded();
            var result = new string[SquadCapacity];
            Array.Copy(data.SquadSlots, result, Math.Min(data.SquadSlots.Length, SquadCapacity));
            return result;
        }

        public static bool SetSquadSlot(int slot, string instanceId)
        {
            EnsureLoaded();
            if (slot < 0 || slot >= SquadCapacity) return false;
            if (!string.IsNullOrEmpty(instanceId) &&
                !data.Creatures.Any(x => x.InstanceId == instanceId)) return false;
            if (!string.IsNullOrEmpty(instanceId))
                for (int i = 0; i < data.SquadSlots.Length; i++)
                    if (i != slot && data.SquadSlots[i] == instanceId) return false;
            string previous = JsonUtility.ToJson(data);
            EnsureSquadSize();
            data.SquadSlots[slot] = instanceId ?? string.Empty;
            return SaveOrRestore(previous);
        }

        public static bool SwapSquadSlots(int first, int second)
        {
            EnsureLoaded();
            if (first < 0 || first >= SquadCapacity || second < 0 || second >= SquadCapacity) return false;
            string previous = JsonUtility.ToJson(data);
            EnsureSquadSize();
            string value = data.SquadSlots[first];
            data.SquadSlots[first] = data.SquadSlots[second];
            data.SquadSlots[second] = value;
            return SaveOrRestore(previous);
        }

        public static CollectionCreatureInstance GetSquadCreature(int slot)
        {
            EnsureLoaded();
            if (slot < 0 || slot >= data.SquadSlots.Length) return null;
            string id = data.SquadSlots[slot];
            var entry = data.Creatures.FirstOrDefault(x => x.InstanceId == id);
            return entry == null ? null : Clone(entry);
        }

        public static bool IsSquadValid()
        {
            EnsureLoaded();
            var assigned = data.SquadSlots.Where(x => !string.IsNullOrEmpty(x)).ToArray();
            if (assigned.Length == 0 || assigned.Distinct().Count() != assigned.Length) return false;
            return assigned.All(id => data.Creatures.Any(creature =>
                creature != null && creature.InstanceId == id));
        }

        private static void EnsureLoaded()
        {
            if (data != null) return;
            string path = SavePath();
            string backupPath = path + ".bak";
            bool primaryExists = File.Exists(path);
            bool backupExists = File.Exists(backupPath);
            CollectionSaveData loaded = Read(path);
            bool restoredFromBackup = false;
            if (loaded == null || (loaded.SaveVersion != 1 && loaded.SaveVersion != 2))
            {
                loaded = backupExists ? Read(backupPath) : null;
                if (loaded != null && loaded.SaveVersion != 1 && loaded.SaveVersion != 2) loaded = null;
                restoredFromBackup = loaded != null;
            }
            if (loaded == null)
            {
                data = new CollectionSaveData();
                EnsureSquadSize();
                if (primaryExists || backupExists)
                {
                    saveBlocked = true;
                    Debug.LogError("GLIKA collection save and backup are unreadable or unsupported. Existing files were preserved; no empty collection will be written.");
                    return;
                }
                ImportLegacyCampaignCollection();
                return;
            }
            data = loaded;
            if (restoredFromBackup)
            {
                try { File.Copy(backupPath, path, true); }
                catch (Exception e) { Debug.LogWarning("GLIKA collection backup recovered in memory but primary save could not be restored: " + e.Message); }
            }
            data.SaveVersion = 2; // v1 migration: Stars defaults to 1 in JsonUtility.
            if (data.Creatures == null) data.Creatures = Array.Empty<CollectionCreatureInstance>();
            if (data.ClaimedRewardIds == null) data.ClaimedRewardIds = Array.Empty<string>();
            data.Shards = Math.Max(0, data.Shards);
            var seenInstances = new HashSet<string>();
            data.Creatures = data.Creatures.Where(x => x != null &&
                !string.IsNullOrEmpty(x.InstanceId) && !string.IsNullOrEmpty(x.CreatureId) &&
                IsValidRarity(x.Rarity) && seenInstances.Add(x.InstanceId)).ToArray();
            // Older saves predate Stars; normalize missing/invalid values to the first rank.
            foreach (var creature in data.Creatures)
                creature.Stars = Math.Max(1, Math.Min(MaxStars, creature.Stars));
            data.ClaimedRewardIds = data.ClaimedRewardIds.Where(x => !string.IsNullOrEmpty(x)).Distinct().ToArray();
            EnsureSquadSize();
            ImportLegacyCampaignCollection();
            var used = new HashSet<string>();
            for (int i = 0; i < data.SquadSlots.Length; i++)
                if (!string.IsNullOrEmpty(data.SquadSlots[i]) &&
                    (!data.Creatures.Any(x => x.InstanceId == data.SquadSlots[i]) || !used.Add(data.SquadSlots[i])))
                    data.SquadSlots[i] = string.Empty;
        }

        private static void ImportLegacyCampaignCollection()
        {
            if (!data.LegacyCampaignImported)
            {
                string previous = JsonUtility.ToJson(data);
                data.LegacyCampaignImported = true;
                try
                {
                    data.StarterRewardClaimed = data.StarterRewardClaimed || CampaignProgress.Current.StarterRareRewardClaimed;
                    foreach (string creatureId in CampaignProgress.GetOwnedCreatureIds())
                    {
                        if (string.IsNullOrEmpty(creatureId) || data.Creatures.Any(x => x.CreatureId == creatureId)) continue;
                        string rarity = SummonService.GetCreatureRarity(creatureId);
                        if (!IsValidRarity(rarity)) continue;
                        var list = new List<CollectionCreatureInstance>(data.Creatures);
                        list.Add(new CollectionCreatureInstance { InstanceId = Guid.NewGuid().ToString("N"), CreatureId = creatureId,
                            Rarity = rarity, AcquiredUtcTicks = DateTime.UtcNow.Ticks, IsNew = false });
                        data.Creatures = list.ToArray();
                    }
                }
                catch (Exception e) { Debug.LogWarning("GLIKA legacy collection import failed: " + e.Message); }
                if (!Save())
                {
                    data = JsonUtility.FromJson<CollectionSaveData>(previous) ?? new CollectionSaveData();
                    return;
                }
            }

            // Map old CreatureId-bound gear to one stable owned copy. Sorting by acquisition
            // time makes the migration deterministic; duplicates retain independent empty slots.
            var ordered = data.Creatures.Where(x => x != null)
                .OrderBy(x => x.AcquiredUtcTicks).ThenBy(x => x.InstanceId, StringComparer.Ordinal).ToArray();
            CampaignProgress.MigrateLegacyEquipmentToInstances(
                ordered.Select(x => x.CreatureId).ToArray(),
                ordered.Select(x => x.InstanceId).ToArray());
        }

        private static CollectionSaveData Read(string path)
        {
            try
            {
                if (!File.Exists(path)) return null;
                string json = File.ReadAllText(path);
                string trimmed = json == null ? string.Empty : json.Trim();
                if (string.IsNullOrEmpty(trimmed) || !trimmed.StartsWith("{", StringComparison.Ordinal) ||
                    !trimmed.EndsWith("}", StringComparison.Ordinal) || !trimmed.Contains("\"SaveVersion\"")) return null;
                var loaded = JsonUtility.FromJson<CollectionSaveData>(trimmed);
                return loaded != null ? loaded : null;
            }
            catch (Exception e) { Debug.LogWarning("GLIKA collection save read failed: " + e.Message); return null; }
        }

        private static string SavePath() { return Path.Combine(Application.persistentDataPath, SaveName); }

        private static bool Save()
        {
            if (saveBlocked)
            {
                Debug.LogError("GLIKA collection save is unreadable; writes are blocked to protect existing data.");
                return false;
            }
            try
            {
                string path = SavePath();
                string temp = path + ".tmp";
                string backup = path + ".bak";
                Directory.CreateDirectory(Path.GetDirectoryName(path));
                File.WriteAllText(temp, JsonUtility.ToJson(data, true));
                if (File.Exists(path))
                {
                    File.Copy(path, backup, true);
                    try { File.Replace(temp, path, null); }
                    catch (PlatformNotSupportedException) { File.Copy(temp, path, true); File.Delete(temp); }
                    catch (IOException) { File.Copy(temp, path, true); File.Delete(temp); }
                }
                else File.Move(temp, path);
                return true;
            }
            catch (Exception e) { Debug.LogError("GLIKA collection save failed: " + e.Message); return false; }
        }

        private static bool SaveOrRestore(string previous) { return Save() || Restore(previous); }
        private static bool Restore(string json)
        {
            data = JsonUtility.FromJson<CollectionSaveData>(json) ?? new CollectionSaveData();
            return false;
        }
        private static void EnsureSquadSize()
        {
            if (data.SquadSlots == null) data.SquadSlots = Array.Empty<string>();
            if (data.SquadSlots.Length == SquadCapacity) return;
            var slots = new string[SquadCapacity];
            Array.Copy(data.SquadSlots, slots, Math.Min(data.SquadSlots.Length, SquadCapacity));
            data.SquadSlots = slots;
        }
        private static CollectionCreatureInstance Clone(CollectionCreatureInstance x)
        {
            return new CollectionCreatureInstance { InstanceId=x.InstanceId, CreatureId=x.CreatureId,
                Rarity=x.Rarity, AcquiredUtcTicks=x.AcquiredUtcTicks, IsFavorite=x.IsFavorite, IsNew=x.IsNew,
                Level=Math.Max(1,x.Level), Stars=Math.Max(1,Math.Min(MaxStars,x.Stars)), Experience=Math.Max(0,x.Experience),
                HasHealthSnapshot=x.HasHealthSnapshot, HealthPermille=x.HasHealthSnapshot ? Math.Max(0, Math.Min(1000, x.HealthPermille)) : 1000 };
        }
        private static bool IsValidRarity(string rarity)
        {
            return rarity == "Common" || rarity == "Uncommon" || rarity == "Rare" ||
                rarity == "Epic" || rarity == "Legendary";
        }
        private static int RarityRank(string rarity)
        {
            switch (rarity) { case "Common": return 1; case "Uncommon": return 2;
                case "Rare": return 3; case "Epic": return 4; case "Legendary": return 5; default: return 0; }
        }
        private static int UpgradeCost(string rarity, int currentStars)
        {
            if (currentStars < 1 || currentStars >= MaxStars) return 0;
            int baseCost;
            switch (rarity)
            {
                case "Common": baseCost = 10; break;
                case "Uncommon": baseCost = 15; break;
                case "Rare": baseCost = 25; break;
                case "Epic": baseCost = 40; break;
                case "Legendary": baseCost = 60; break;
                default: return 0;
            }
            // Cost rises at each star rank; cap arithmetic safely.
            long cost = (long)baseCost * currentStars;
            return cost >= int.MaxValue ? int.MaxValue : (int)cost;
        }
        private static int ShardsFor(string rarity)
        {
            switch (rarity) { case "Common": return 5; case "Uncommon": return 10;
                case "Rare": return 25; case "Epic": return 60; case "Legendary": return 150; default: return 0; }
        }
        private static int SaturatingAdd(int a, int b)
        {
            long sum = (long)Math.Max(0, a) + Math.Max(0, b);
            return sum >= int.MaxValue ? int.MaxValue : (int)sum;
        }
    }
}
