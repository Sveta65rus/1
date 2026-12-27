#!/usr/bin/env python3
"""Generate the summon runtime into the disposable Unity project copy only."""
from pathlib import Path
import json
import shutil

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "GLIKA-SUMMONERS-UNITY"
DATA = ROOT / "GLIKA-SUMMONERS-PATCHES" / "Data"
RESOURCE_DIR = PROJECT / "Assets" / "Resources"
RUNTIME_DIR = PROJECT / "Assets" / "_Project" / "Scripts" / "Summoning"

catalog_path = DATA / "CreatureCatalog.v1.json"
odds_path = DATA / "SummonProbabilities.v1.json"
for path in (catalog_path, odds_path):
    if not path.is_file():
        raise SystemExit("Missing summon data file: " + str(path))

catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
odds = json.loads(odds_path.read_text(encoding="utf-8"))
if catalog.get("schemaVersion") != 1 or odds.get("schemaVersion") != 1:
    raise SystemExit("Unsupported summon data schema version")

RESOURCE_DIR.mkdir(parents=True, exist_ok=True)
RUNTIME_DIR.mkdir(parents=True, exist_ok=True)
shutil.copyfile(catalog_path, RESOURCE_DIR / "GLIKA_CreatureCatalog.json")
shutil.copyfile(odds_path, RESOURCE_DIR / "GLIKA_SummonProbabilities.json")

source = r'''using System;
using System.Collections.Generic;
using UnityEngine;

namespace Glika.Summoners
{
    [Serializable]
    internal sealed class SummonCatalogFile
    {
        public int schemaVersion;
        public SummonCreatureRecord[] creatures;
    }

    [Serializable]
    internal sealed class SummonCreatureRecord
    {
        public string id;
        public string name;
        public string rarity;
        public string faction;
        public string @class;
        public string element;
        public SummonStatsRecord stats;
        public SummonSkillRecord signatureSkill;
        public string lore;
    }

    [Serializable]
    internal sealed class SummonStatsRecord
    {
        public int hp;
        public int attack;
        public int defense;
        public int speed;
    }

    [Serializable]
    internal sealed class SummonSkillRecord
    {
        public string id;
        public string name;
        public string effect;
        public float power;
        public int cooldownTurns;
        public string targetRule;
    }

    [Serializable]
    internal sealed class SummonOddsFile
    {
        public int schemaVersion;
        public string configId;
        public int probabilityTotal;
        public SummonScrollOdds[] scrolls;
    }

    [Serializable]
    internal sealed class SummonScrollOdds
    {
        public string id;
        public string name;
        public SummonRarityWeights rarityWeights;
    }

    [Serializable]
    internal sealed class SummonRarityWeights
    {
        public int Common;
        public int Uncommon;
        public int Rare;
        public int Epic;
        public int Legendary;

        public int Get(string rarity)
        {
            switch (rarity)
            {
                case "Common": return Common;
                case "Uncommon": return Uncommon;
                case "Rare": return Rare;
                case "Epic": return Epic;
                case "Legendary": return Legendary;
                default: return 0;
            }
        }
    }

    public sealed class SummonResult
    {
        public string ScrollId { get; internal set; }
        public string CreatureId { get; internal set; }
        public string DisplayName { get; internal set; }
        public string Rarity { get; internal set; }
        public string Faction { get; internal set; }
        public string Class { get; internal set; }
        public string Element { get; internal set; }
        public int RarityRoll { get; internal set; }
        public int PoolSize { get; internal set; }
        internal SummonCreatureRecord Creature { get; set; }
    }

    /// <summary>
    /// Resolves the BASIC scroll: weighted rarity first, then uniform creature choice
    /// inside the selected rarity. This service does not consume inventory or persist
    /// ownership; those operations require the collection/save migration stage.
    /// </summary>
    public static class SummonService
    {
        private const string CatalogResource = "GLIKA_CreatureCatalog";
        private const string OddsResource = "GLIKA_SummonProbabilities";
        private const string BasicScrollId = "BASIC";
        private const int RollRange = 10000;

        private static SummonCatalogFile catalog;
        private static SummonOddsFile odds;
        private static string loadError;

        public static bool TrySummonBasic(out SummonResult result, out string error)
        {
            result = null;
            if (!EnsureLoaded(out error)) return false;

            SummonScrollOdds scroll = FindBasicScroll();
            if (scroll == null || scroll.rarityWeights == null)
            {
                error = "Basic summon scroll configuration is missing.";
                return false;
            }

            int roll = UnityEngine.Random.Range(0, RollRange);
            string rarity = ResolveRarity(scroll.rarityWeights, roll);
            if (rarity == null)
            {
                error = "Basic summon scroll probabilities are invalid.";
                return false;
            }

            var pool = new List<SummonCreatureRecord>();
            foreach (SummonCreatureRecord creature in catalog.creatures)
            {
                if (creature != null && string.Equals(creature.rarity, rarity, StringComparison.Ordinal))
                    pool.Add(creature);
            }

            if (pool.Count == 0)
            {
                error = "No creatures are currently available for rarity: " + rarity;
                return false;
            }

            int index = UnityEngine.Random.Range(0, pool.Count);
            SummonCreatureRecord selected = pool[index];
            result = BuildResult(selected, BasicScrollId, roll, pool.Count);
            result.Creature = selected;
            error = null;
            return true;
        }


        public static bool TryClaimStarterRare(out SummonResult result, out string error)
        {
            result = null;
            if (!EnsureLoaded(out error)) return false;
            if (CampaignProgress.Current.StarterRareRewardClaimed)
            {
                error = "The guaranteed starter creature has already been claimed.";
                return false;
            }

            var eligible = new List<SummonCreatureRecord>();
            foreach (SummonCreatureRecord creature in catalog.creatures)
                if (creature != null && (creature.rarity == "Rare" ||
                    creature.rarity == "Epic" || creature.rarity == "Legendary") &&
                    !CampaignProgress.HasOwnedCreature(creature.id))
                    eligible.Add(creature);

            if (eligible.Count == 0)
            {
                error = "No Rare-or-better starter creatures are available in the catalog.";
                return false;
            }

            SummonCreatureRecord selected = eligible[UnityEngine.Random.Range(0, eligible.Count)];
            if (!CampaignProgress.TryGrantStarterRare(selected.id, selected.rarity))
            {
                error = "Starter reward could not be saved or was already claimed.";
                return false;
            }
            result = BuildResult(selected, "STARTER_RARE", -1, eligible.Count);
            error = null;
            return true;
        }

        public static bool TryClaimBasicSummonReward(out SummonResult result, out string error)
        {
            result = null;
            // Duplicate protection: keep the configured rarity roll, but retry a bounded
            // number of times when the chosen creature is already in the collection.
            const int maxAttempts = 64;
            for (int attempt = 0; attempt < maxAttempts; attempt++)
            {
                if (!TrySummonBasic(out SummonResult rolled, out error)) return false;
                if (CampaignProgress.HasOwnedCreature(rolled.CreatureId)) continue;
                if (!CampaignProgress.TryGrantSummonReward(rolled.CreatureId, rolled.Rarity))
                {
                    error = "Summon result could not be saved. No duplicate was added.";
                    return false;
                }
                result = rolled;
                error = null;
                return true;
            }
            error = "No unowned creature was found after 64 summon rolls. Collection may be complete.";
            return false;
        }

        private static SummonResult BuildResult(SummonCreatureRecord selected, string scrollId, int roll, int poolSize)
        {
            return new SummonResult
            {
                ScrollId = scrollId,
                CreatureId = selected.id,
                DisplayName = selected.name,
                Rarity = selected.rarity,
                Faction = selected.faction,
                Class = selected.@class,
                Element = selected.element,
                RarityRoll = roll,
                PoolSize = poolSize
            };
        }

        // Deterministic resolver exposed for automated tests and boundary verification.
        public static bool TryResolveBasicRoll(int rarityRoll, int creatureIndex,
            out SummonResult result, out string error)
        {
            result = null;
            if (!EnsureLoaded(out error)) return false;
            if (rarityRoll < 0 || rarityRoll >= RollRange)
            {
                error = "Rarity roll must be between 0 and 9999.";
                return false;
            }

            SummonScrollOdds scroll = FindBasicScroll();
            if (scroll == null || scroll.rarityWeights == null)
            {
                error = "Basic summon scroll configuration is missing.";
                return false;
            }

            string rarity = ResolveRarity(scroll.rarityWeights, rarityRoll);
            if (rarity == null)
            {
                error = "Basic summon scroll probabilities are invalid.";
                return false;
            }

            var pool = new List<SummonCreatureRecord>();
            foreach (SummonCreatureRecord creature in catalog.creatures)
                if (creature != null && string.Equals(creature.rarity, rarity, StringComparison.Ordinal))
                    pool.Add(creature);

            if (pool.Count == 0)
            {
                error = "No creatures are currently available for rarity: " + rarity;
                return false;
            }
            if (creatureIndex < 0 || creatureIndex >= pool.Count)
            {
                error = "Creature index is outside the selected rarity pool.";
                return false;
            }

            SummonCreatureRecord selected = pool[creatureIndex];
            result = new SummonResult
            {
                ScrollId = BasicScrollId,
                CreatureId = selected.id,
                DisplayName = selected.name,
                Rarity = selected.rarity,
                Faction = selected.faction,
                Class = selected.@class,
                Element = selected.element,
                RarityRoll = rarityRoll,
                PoolSize = pool.Count,
                Creature = selected
            };
            error = null;
            return true;
        }

        private static string ResolveRarity(SummonRarityWeights weights, int roll)
        {
            int total = weights.Common + weights.Uncommon + weights.Rare +
                        weights.Epic + weights.Legendary;
            if (total != RollRange || roll < 0 || roll >= total) return null;

            int boundary = weights.Common;
            if (roll < boundary) return "Common";
            boundary += weights.Uncommon;
            if (roll < boundary) return "Uncommon";
            boundary += weights.Rare;
            if (roll < boundary) return "Rare";
            boundary += weights.Epic;
            if (roll < boundary) return "Epic";
            boundary += weights.Legendary;
            return roll < boundary ? "Legendary" : null;
        }

        private static SummonScrollOdds FindBasicScroll()
        {
            if (odds == null || odds.scrolls == null) return null;
            foreach (SummonScrollOdds scroll in odds.scrolls)
                if (scroll != null && string.Equals(scroll.id, BasicScrollId, StringComparison.Ordinal))
                    return scroll;
            return null;
        }

        private static bool EnsureLoaded(out string error)
        {
            error = null;
            if (catalog != null && odds != null) return true;
            if (!string.IsNullOrEmpty(loadError))
            {
                error = loadError;
                return false;
            }

            TextAsset catalogAsset = Resources.Load<TextAsset>(CatalogResource);
            TextAsset oddsAsset = Resources.Load<TextAsset>(OddsResource);
            if (catalogAsset == null || oddsAsset == null)
            {
                loadError = "Summon catalog or probability resource is missing.";
                error = loadError;
                return false;
            }

            try
            {
                catalog = JsonUtility.FromJson<SummonCatalogFile>(catalogAsset.text);
                odds = JsonUtility.FromJson<SummonOddsFile>(oddsAsset.text);
                if (catalog == null || catalog.schemaVersion != 1 || catalog.creatures == null ||
                    odds == null || odds.schemaVersion != 1 || odds.probabilityTotal != RollRange)
                {
                    loadError = "Summon data schema is invalid or unsupported.";
                    error = loadError;
                    return false;
                }
                SummonScrollOdds basic = FindBasicScroll();
                if (basic == null || basic.rarityWeights == null ||
                    basic.rarityWeights.Common < 0 || basic.rarityWeights.Uncommon < 0 ||
                    basic.rarityWeights.Rare < 0 || basic.rarityWeights.Epic < 0 ||
                    basic.rarityWeights.Legendary < 0 ||
                    basic.rarityWeights.Common + basic.rarityWeights.Uncommon +
                    basic.rarityWeights.Rare + basic.rarityWeights.Epic +
                    basic.rarityWeights.Legendary != RollRange)
                {
                    loadError = "Basic summon scroll weights must sum to 10000.";
                    error = loadError;
                    return false;
                }
                return true;
            }
            catch (Exception exception)
            {
                loadError = "Unable to parse summon data: " + exception.Message;
                error = loadError;
                return false;
            }
        }
    }
}
'''


# Award the one-time starter automatically on a genuinely new save, before stage selection.
battle_path = PROJECT / "Assets" / "_Project" / "Scripts" / "Battle" / "BattlePrototype.cs"
if not battle_path.is_file():
    raise SystemExit("BattlePrototype.cs missing from disposable Unity copy")
battle = battle_path.read_text(encoding="utf-8")
start_marker = '            WriteLog("CHOOSE A CAMPAIGN STAGE TO BEGIN THE SUMMONING.");'
starter_startup = """            string startupMessage = "CHOOSE A CAMPAIGN STAGE TO BEGIN THE SUMMONING.";
            if (!CampaignProgress.Current.StarterRareRewardClaimed)
            {
                if (SummonService.TryClaimStarterRare(out SummonResult starter, out string starterError))
                    startupMessage = "STARTER REWARD: " + starter.DisplayName + " (" + starter.Rarity + ") JOINED YOUR COLLECTION.";
                else
                    Debug.LogWarning("[GLIKA] Starter reward was not granted: " + starterError);
            }
            WriteLog(startupMessage);"""
if start_marker not in battle:
    raise SystemExit("BattlePrototype startup reward insertion point missing")
battle = battle.replace(start_marker, starter_startup, 1)
battle_path.write_text(battle, encoding="utf-8")

campaign_path = PROJECT / "Assets" / "_Project" / "Scripts" / "Campaign" / "CampaignProgress.cs"
if not campaign_path.is_file():
    raise SystemExit("CampaignProgress.cs missing from disposable copy")
campaign = campaign_path.read_text(encoding="utf-8")

def replace_once(text, old, new, label):
    if old not in text:
        raise SystemExit("CampaignProgress patch point missing: " + label)
    return text.replace(old, new, 1)

campaign = replace_once(campaign,
    "    [Serializable]\n    public sealed class InventoryItemData",
    "    [Serializable]\n    public sealed class OwnedCreatureData\n    {\n        public string CreatureId;\n        public string Rarity;\n        public long AcquiredUtcTicks;\n    }\n\n    [Serializable]\n    public sealed class InventoryItemData",
    "owned data model")
campaign = replace_once(campaign, "public int SaveVersion = 3;", "public int SaveVersion = 4;", "save version")
campaign = replace_once(campaign,
    "        public CreatureHealthData[] CreatureHealth = Array.Empty<CreatureHealthData>();",
    "        public CreatureHealthData[] CreatureHealth = Array.Empty<CreatureHealthData>();\n        public OwnedCreatureData[] OwnedCreatures = Array.Empty<OwnedCreatureData>();\n        public bool StarterRareRewardClaimed;",
    "collection fields")
campaign = replace_once(campaign,
    "            if (loaded.SaveVersion != 3) return;\n",
    "            if (loaded.SaveVersion == 3)\n            {\n                loaded.OwnedCreatures = Array.Empty<OwnedCreatureData>();\n                loaded.StarterRareRewardClaimed = false;\n                loaded.SaveVersion = 4;\n            }\n            if (loaded.SaveVersion != 4) return;\n",
    "save migration")
campaign = replace_once(campaign,
    "            if (loaded.CreatureHealth == null) loaded.CreatureHealth = Array.Empty<CreatureHealthData>();",
    "            if (loaded.CreatureHealth == null) loaded.CreatureHealth = Array.Empty<CreatureHealthData>();\n            if (loaded.OwnedCreatures == null) loaded.OwnedCreatures = Array.Empty<OwnedCreatureData>();",
    "collection null guard")
campaign = replace_once(campaign,
    "(loaded.SaveVersion != 1 && loaded.SaveVersion != 2 && loaded.SaveVersion != 3)",
    "(loaded.SaveVersion != 1 && loaded.SaveVersion != 2 && loaded.SaveVersion != 3 && loaded.SaveVersion != 4)",
    "save reader versions")
campaign = replace_once(campaign,
    "            data.CreatureHealth = savedHealth.ToArray();\n        }",
    "            data.CreatureHealth = savedHealth.ToArray();\n\n            var owned = new System.Collections.Generic.List<OwnedCreatureData>();\n            var ownedIds = new System.Collections.Generic.HashSet<string>();\n            foreach (var entry in data.OwnedCreatures ?? Array.Empty<OwnedCreatureData>())\n            {\n                if (entry == null || string.IsNullOrEmpty(entry.CreatureId) || !entry.CreatureId.StartsWith(\"GLK-\", StringComparison.Ordinal) || entry.CreatureId.Length > 40 || ownedIds.Contains(entry.CreatureId)) continue;\n                ownedIds.Add(entry.CreatureId);\n                owned.Add(entry);\n            }\n            data.OwnedCreatures = owned.ToArray();\n        }",
    "owned collection normalization")
collection_api = """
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

        public static bool TryGrantStarterRare(string creatureId, string rarity)
        {
            EnsureLoaded();
            if (current.StarterRareRewardClaimed || string.IsNullOrEmpty(creatureId)) return false;
            if (rarity != "Rare" && rarity != "Epic" && rarity != "Legendary") return false;
            if (!creatureId.StartsWith("GLK-", StringComparison.Ordinal) || HasOwnedCreature(creatureId)) return false;
            string previous = JsonUtility.ToJson(current);
            var list = new System.Collections.Generic.List<OwnedCreatureData>(current.OwnedCreatures ?? Array.Empty<OwnedCreatureData>());
            list.Add(new OwnedCreatureData { CreatureId = creatureId, Rarity = rarity, AcquiredUtcTicks = DateTime.UtcNow.Ticks });
            current.OwnedCreatures = list.ToArray();
            current.StarterRareRewardClaimed = true;
            if (Save()) return true;
            current = JsonUtility.FromJson<CampaignSaveData>(previous) ?? new CampaignSaveData();
            return false;
        }

        public static bool TryGrantSummonReward(string creatureId, string rarity)
        {
            EnsureLoaded();
            if (string.IsNullOrEmpty(creatureId) || string.IsNullOrEmpty(rarity) ||
                !creatureId.StartsWith("GLK-", StringComparison.Ordinal) || HasOwnedCreature(creatureId)) return false;
            string previous = JsonUtility.ToJson(current);
            var list = new System.Collections.Generic.List<OwnedCreatureData>(current.OwnedCreatures ?? Array.Empty<OwnedCreatureData>());
            list.Add(new OwnedCreatureData { CreatureId = creatureId, Rarity = rarity, AcquiredUtcTicks = DateTime.UtcNow.Ticks });
            current.OwnedCreatures = list.ToArray();
            if (Save()) return true;
            current = JsonUtility.FromJson<CampaignSaveData>(previous) ?? new CampaignSaveData();
            return false;
        }

"""
campaign = replace_once(campaign, "        private static int SaturatingAdd(int currentValue, int increment)", collection_api + "        private static int SaturatingAdd(int currentValue, int increment)", "collection API")
campaign_path.write_text(campaign, encoding="utf-8")

target = RUNTIME_DIR / "SummonService.cs"
target.write_text(source, encoding="utf-8")
print("Generated SummonService.cs and copied summon JSON resources into disposable Unity project.")
