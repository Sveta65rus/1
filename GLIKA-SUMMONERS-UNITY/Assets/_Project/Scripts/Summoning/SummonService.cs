using System;
using System.Collections.Generic;
using System.Linq;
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
        public int durationTurns;
        public int secondaryPower;
        public bool chainToNextEnemy;
        public float chainDamageRatio;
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
        public string RewardId { get; internal set; }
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

        public static bool TrySummonBasic(out SummonResult result, out string error) { return TrySummonScroll(BasicScrollId, out result, out error); }
        public static bool TrySummonRare(out SummonResult result, out string error) { return TrySummonScroll("RARE", out result, out error); }
        public static bool TrySummonLegendary(out SummonResult result, out string error) { return TrySummonScroll("LEGENDARY", out result, out error); }

        public static bool TrySummonScroll(string scrollId, out SummonResult result, out string error)
        {
            result = null;
            if (string.IsNullOrEmpty(scrollId))
            {
                error = "Summon scroll id is missing.";
                return false;
            }
            if (!EnsureLoaded(out error)) return false;

            SummonScrollOdds scroll = FindScroll(scrollId);
            if (scroll == null || scroll.rarityWeights == null)
            {
                error = "Summon scroll configuration is missing: " + scrollId;
                return false;
            }

            int roll = UnityEngine.Random.Range(0, RollRange);
            string rarity = ResolveRarity(scroll.rarityWeights, roll);
            if (rarity == null)
            {
                error = "Summon scroll probabilities are invalid: " + scrollId;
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
            result = BuildResult(selected, scrollId, roll, pool.Count);
            result.Creature = selected;
            error = null;
            return true;
        }


        public static bool TryClaimStarterRare(out SummonResult result, out string error)
        {
            result = null;
            if (!EnsureLoaded(out error)) return false;
            if (CollectionRosterService.StarterRewardClaimed)
            {
                error = "The guaranteed starter creature has already been claimed.";
                return false;
            }

            var eligible = new List<SummonCreatureRecord>();
            foreach (SummonCreatureRecord creature in catalog.creatures)
                if (creature != null && (creature.rarity == "Rare" ||
                    creature.rarity == "Epic" || creature.rarity == "Legendary"))
                    eligible.Add(creature);

            if (eligible.Count == 0)
            {
                error = "No Rare-or-better starter creatures are available in the catalog.";
                return false;
            }

            SummonCreatureRecord selected = eligible[UnityEngine.Random.Range(0, eligible.Count)];
            if (!CampaignProgress.TryGrantStarterRare(selected.id, selected.rarity, Guid.NewGuid().ToString("N")))
            {
                error = "Starter reward could not be saved or was already claimed.";
                return false;
            }
            result = BuildResult(selected, "STARTER_RARE", -1, eligible.Count);
            error = null;
            return true;
        }

        public static bool TryClaimBasicSummonReward(out SummonResult result, out string error) { return TryClaimScrollReward("BASIC", out result, out error); }
        public static bool TryClaimRareSummonReward(out SummonResult result, out string error) { return TryClaimScrollReward("RARE", out result, out error); }
        public static bool TryClaimLegendarySummonReward(out SummonResult result, out string error) { return TryClaimScrollReward("LEGENDARY", out result, out error); }

        public static bool TryClaimScrollReward(string scrollId, out SummonResult result, out string error)
        {
            result = null;
            if (!IsSupportedSummonScroll(scrollId)) { error = "Unsupported summon scroll."; return false; }
            if (CampaignProgress.GetInventoryQuantity(scrollId + "_SUMMON_SCROLL") <= 0)
            { error = "No " + scrollId + " summon scroll is available. The summon was not rolled."; return false; }
            if (!TrySummonScroll(scrollId, out SummonResult rolled, out error)) return false;
            if (!CampaignProgress.TryConsumeSummonScroll(scrollId))
            { error = "Summon scroll could not be consumed. No reward was committed."; return false; }
            if (!CampaignProgress.TryGrantSummonReward(rolled.CreatureId, rolled.Rarity, rolled.RewardId))
            {
                CampaignProgress.GrantSummonScroll(scrollId, 1);
                error = "Summon result was not committed; the scroll was refunded. No automatic reroll was performed.";
                return false;
            }
            result = rolled; error = null; return true;
        }


        private static bool IsSupportedSummonScroll(string id) { return id == "BASIC" || id == "RARE" || id == "LEGENDARY"; }

        private static SummonResult BuildResult(SummonCreatureRecord selected, string scrollId, int roll, int poolSize)
        {
            return new SummonResult
            {
                RewardId = Guid.NewGuid().ToString("N"),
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

        public static string GetCreatureClass(string creatureId)
        {
            string error;
            if (!EnsureLoaded(out error) || string.IsNullOrEmpty(creatureId)) return string.Empty;
            foreach (SummonCreatureRecord creature in catalog.creatures)
                if (creature != null && creature.id == creatureId) return creature.@class ?? string.Empty;
            return string.Empty;
        }

        public static string[] GetCatalogCreatureIds()
        {
            string error;
            if (!EnsureLoaded(out error) || catalog == null || catalog.creatures == null) return Array.Empty<string>();
            return catalog.creatures.Where(x => x != null && !string.IsNullOrEmpty(x.id)).Select(x => x.id).Distinct(StringComparer.Ordinal).ToArray();
        }

        public static string GetCreatureName(string creatureId)
        {
            string error;
            if (!EnsureLoaded(out error) || string.IsNullOrEmpty(creatureId)) return creatureId ?? string.Empty;
            foreach (SummonCreatureRecord creature in catalog.creatures)
                if (creature != null && creature.id == creatureId) return creature.name ?? creatureId;
            return creatureId;
        }

        public static string GetCreatureRarity(string creatureId)
        {
            string error;
            if (!EnsureLoaded(out error) || string.IsNullOrEmpty(creatureId)) return string.Empty;
            foreach (SummonCreatureRecord creature in catalog.creatures)
                if (creature != null && creature.id == creatureId) return creature.rarity ?? string.Empty;
            return string.Empty;
        }

        public static int GetCreaturePower(string creatureId)
        {
            int hp, attack, defense, speed; string element;
            return TryGetCreatureStats(creatureId, out hp, out attack, out defense, out speed, out element)
                ? hp + attack + defense + speed : 0;
        }

        public static bool TryGetCreatureSkillData(string creatureId, out string skillName, out string effect, out float power, out int cooldown, out string targetRule, out int duration, out int secondaryPower, out bool chainToNextEnemy, out float chainDamageRatio)
        {
            skillName=effect=targetRule=string.Empty; power=1f; cooldown=3; duration=0; secondaryPower=0; chainToNextEnemy=false; chainDamageRatio=.5f;
            string error;
            if (!EnsureLoaded(out error) || string.IsNullOrEmpty(creatureId)) return false;
            foreach (SummonCreatureRecord creature in catalog.creatures)
            {
                if (creature == null || creature.id != creatureId || creature.signatureSkill == null) continue;
                skillName=creature.signatureSkill.name ?? string.Empty;
                effect=creature.signatureSkill.effect ?? string.Empty;
                power=creature.signatureSkill.power;
                cooldown=creature.signatureSkill.cooldownTurns;
                targetRule=creature.signatureSkill.targetRule ?? string.Empty;
                duration=creature.signatureSkill.durationTurns;
                secondaryPower=creature.signatureSkill.secondaryPower;
                chainToNextEnemy=creature.signatureSkill.chainToNextEnemy;
                chainDamageRatio=creature.signatureSkill.chainDamageRatio;
                bool validEffect =
                    (effect=="Damage" && targetRule=="EnemySingle") ||
                    (effect=="Heal" && targetRule=="AllyLowestHpRatio") ||
                    ((effect=="Shield" || effect=="Buff") && targetRule=="SelfOrAlly") ||
                    ((effect=="ApplyBurn" || effect=="Freeze" || effect=="Stun") && targetRule=="EnemySingle");
                bool validNumbers = !float.IsNaN(power) && !float.IsInfinity(power) && power>0f &&
                    cooldown>=1 && duration>=0 && secondaryPower>=0 &&
                    !float.IsNaN(chainDamageRatio) && !float.IsInfinity(chainDamageRatio) &&
                    chainDamageRatio>=0f && chainDamageRatio<=1f;
                bool validDuration = ((effect!="ApplyBurn" && effect!="Freeze" && effect!="Stun") || duration>=1) &&
                    (effect!="ApplyBurn" || secondaryPower>=1);
                return !string.IsNullOrEmpty(skillName) && validEffect && validNumbers && validDuration;
            }
            return false;
        }

        public static bool TryGetCreatureStats(string creatureId, out int hp, out int attack, out int defense, out int speed, out string element)
        {
            hp=attack=defense=speed=0; element=string.Empty;
            string error;
            if (!EnsureLoaded(out error) || string.IsNullOrEmpty(creatureId)) return false;
            foreach (SummonCreatureRecord creature in catalog.creatures)
            {
                if (creature == null || creature.id != creatureId || creature.stats == null) continue;
                hp=creature.stats.hp; attack=creature.stats.attack; defense=creature.stats.defense;
                speed=creature.stats.speed; element=creature.element ?? string.Empty;
                return hp>0 && attack>0 && defense>0 && speed>0;
            }
            return false;
        }

        public static string GetCreatureCardSummary(string creatureId)
        {
            string error;
            if (!EnsureLoaded(out error)) return "CARD DATA UNAVAILABLE: "+error;
            foreach (SummonCreatureRecord creature in catalog.creatures)
            {
                if (creature == null || creature.id != creatureId) continue;
                var stats=creature.stats; var skill=creature.signatureSkill;
                return creature.name+"  //  "+GlikaRussianLocalization.Translate(creature.rarity)+"\nФракция: "+GlikaRussianLocalization.Translate(creature.faction)+"   Класс: "+GlikaRussianLocalization.Translate(creature.@class)+
                    "\nСтихия: "+GlikaRussianLocalization.Translate(creature.element)+"\nЗдоровье: "+stats.hp+"   Атака: "+stats.attack+"   Защита: "+stats.defense+"   Скорость: "+stats.speed+
                    "\n\nУмение: "+GlikaRussianLocalization.Translate(skill.name)+"\n"+GlikaRussianLocalization.Translate(skill.effect)+"  |  сила "+skill.power+"  |  перезарядка "+skill.cooldownTurns+
                    "\nЦель: "+GlikaRussianLocalization.Translate(skill.targetRule);
            }
            return "UNKNOWN CREATURE: "+creatureId;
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

        private static SummonScrollOdds FindBasicScroll() { return FindScroll(BasicScrollId); }
        private static SummonScrollOdds FindScroll(string id)
        {
            if (odds == null || odds.scrolls == null) return null;
            foreach (SummonScrollOdds scroll in odds.scrolls)
                if (scroll != null && string.Equals(scroll.id, id, StringComparison.Ordinal)) return scroll;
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
