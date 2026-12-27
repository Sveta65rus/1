#!/usr/bin/env python3
"""Generate the summon runtime into the disposable Unity project copy only."""
from pathlib import Path
import json
import shutil

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT.parent / "GLIKA-SUMMONERS-UNITY"
DATA = ROOT / "Data"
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
            result = new SummonResult
            {
                ScrollId = BasicScrollId,
                CreatureId = selected.id,
                DisplayName = selected.name,
                Rarity = selected.rarity,
                Faction = selected.faction,
                Class = selected.@class,
                Element = selected.element,
                RarityRoll = roll,
                PoolSize = pool.Count,
                Creature = selected
            };
            error = null;
            return true;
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
target = RUNTIME_DIR / "SummonService.cs"
target.write_text(source, encoding="utf-8")
print("Generated SummonService.cs and copied summon JSON resources into disposable Unity project.")
