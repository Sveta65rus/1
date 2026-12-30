#!/usr/bin/env python3
"""Generate the summon runtime into the disposable Unity project copy only."""
from pathlib import Path
import json
import shutil

PATCH_DIR = Path(__file__).resolve().parent
REPO_ROOT = PATCH_DIR.parent
PROJECT = REPO_ROOT / "GLIKA-SUMMONERS-UNITY"
DATA = PATCH_DIR / "Data"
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
                return creature.name+"  //  "+creature.rarity+"\nFACTION: "+creature.faction+"   CLASS: "+creature.@class+
                    "   ELEMENT: "+creature.element+"\nHP: "+stats.hp+"   ATK: "+stats.attack+"   DEF: "+stats.defense+"   SPD: "+stats.speed+
                    "\n\nSIGNATURE: "+skill.name+"\n"+skill.effect+"  |  POWER "+skill.power+"  |  COOLDOWN "+skill.cooldownTurns+
                    "\nTARGET: "+skill.targetRule+"\n\n"+creature.lore;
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
'''


# Award the one-time starter automatically on a genuinely new save, before stage selection.
battle_path = PROJECT / "Assets" / "_Project" / "Scripts" / "Battle" / "BattlePrototype.cs"
if not battle_path.is_file():
    raise SystemExit("BattlePrototype.cs missing from disposable Unity copy")
battle = battle_path.read_text(encoding="utf-8")
battle = battle.replace(
    "private Text collectionText, stageInfoText;",
    "private Text collectionText, stageInfoText;\n        private CollectionRosterPanel rosterPanel;", 1)
battle = battle.replace(
    "collectionCloseButton.gameObject.SetActive(false);\n            for (int i=0;i<EquipmentCatalog.Items.Count;i++)",
    "collectionCloseButton.gameObject.SetActive(false);\n            rosterPanel = gameObject.AddComponent<CollectionRosterPanel>();\n            rosterPanel.Initialize(safeAreaRoot, ToggleCollection);\n            for (int i=0;i<EquipmentCatalog.Items.Count;i++)", 1)
battle = battle.replace(
    "if (collectionText != null) collectionText.gameObject.SetActive(collectionOpen);\n            if (collectionCloseButton != null)",
    "if (collectionText != null) collectionText.gameObject.SetActive(false);\n            if (rosterPanel != null) rosterPanel.SetVisible(collectionOpen);\n            if (collectionCloseButton != null)", 1)
battle = battle.replace(
    "if (collectionText != null) collectionText.gameObject.SetActive(false);\n            if (collectionCloseButton != null) collectionCloseButton.gameObject.SetActive(false);",
    "if (collectionText != null) collectionText.gameObject.SetActive(false);\n            if (rosterPanel != null) rosterPanel.SetVisible(false);\n            if (collectionCloseButton != null) collectionCloseButton.gameObject.SetActive(false);", 1)
battle = battle.replace(
    "if (!CampaignProgress.Current.StarterRareRewardClaimed)",
    "if (!CollectionRosterService.StarterRewardClaimed)", 1)
battle = battle.replace(
    "public readonly string Name, Element;",
    "public readonly string Name, Element, CreatureId, InstanceId, SkillName, SkillEffect, SkillTargetRule;\n            public readonly float SkillPower, SkillChainDamageRatio;\n            public readonly int SkillCooldownTurns, SkillDurationTurns, SkillSecondaryPower;\n            public readonly bool SkillChainToNextEnemy;\n            public readonly int Level;", 1)
battle = battle.replace(
    "public CreatureSpec(string name, string element, int hp, int attack, int defense, int speed, Color color, CreatureDefinition definition = null)\n            { Name=name; Element=element; Hp=hp; Attack=attack; Defense=defense; Speed=speed; Color=color; Definition=definition; }",
    "public CreatureSpec(string name, string element, int hp, int attack, int defense, int speed, Color color, string skillName=null, string skillEffect=null, float skillPower=1f, int skillCooldown=3, string skillTargetRule=null, int skillDuration=0, int skillSecondaryPower=0, bool skillChainToNextEnemy=false, float skillChainDamageRatio=.5f, int level=1, string creatureId=null, string instanceId=null, CreatureDefinition definition=null)\n            { Name=name; Element=element; CreatureId=string.IsNullOrEmpty(creatureId)?name:creatureId; InstanceId=instanceId; Hp=hp; Attack=attack; Defense=defense; Speed=speed; Color=color; SkillName=skillName; SkillEffect=skillEffect; SkillPower=skillPower; SkillCooldownTurns=skillCooldown; SkillTargetRule=skillTargetRule; SkillDurationTurns=skillDuration; SkillSecondaryPower=skillSecondaryPower; SkillChainToNextEnemy=skillChainToNextEnemy; SkillChainDamageRatio=skillChainDamageRatio; Level=Mathf.Max(1,level); Definition=definition; }", 1)
battle = battle.replace(
    "int creatureLevel = ally ? CampaignProgress.GetCreatureLevel(spec.Name) : 1;",
    "int creatureLevel = ally ? Mathf.Max(spec.Level, CampaignProgress.GetCreatureLevel(spec.CreatureId ?? spec.Name)) : 1;", 1)
battle = battle.replace(
    "public string Name, Element;\n            public SkillDefinition SignatureSkill;\n            public int MaxHp, Hp, Attack, Defense, Speed, Cooldown, EnemySkillCooldown, BossControlCooldown, Shield, BurnTurns, BurnDamage, StunTurns, FreezeTurns;",
    "public string Name, Element, CreatureId, InstanceId, SkillName, SkillEffect, SkillTargetRule;\n            public SkillDefinition SignatureSkill;\n            public CreatureDefinition Definition;\n            public float SkillPower, SkillChainDamageRatio;\n            public int SkillCooldownTurns, SkillDurationTurns, SkillSecondaryPower, BuffTurns, BuffAttackBonus;\n            public bool SkillChainToNextEnemy;\n            public AbilityRuntimeState AbilityState;\n            public int MaxHp, Hp, Attack, Defense, Speed, Cooldown, EnemySkillCooldown, BossControlCooldown, Shield, BurnTurns, BurnDamage, StunTurns, FreezeTurns;", 1)
battle = battle.replace(
    "Speed=Mathf.Max(1, spec.Speed + (equipment == null ? 0 : equipment.Speed)),SignatureSkill=ally && spec.Definition != null ? spec.Definition.SignatureSkill : null,IsAlly=ally,IsBoss=isBoss,Lane=lane};",
    "Speed=Mathf.Max(1, spec.Speed + (equipment == null ? 0 : equipment.Speed)),CreatureId=spec.CreatureId,InstanceId=spec.InstanceId,SkillName=spec.SkillName,SkillEffect=spec.SkillEffect,SkillPower=spec.SkillPower,SkillCooldownTurns=spec.SkillCooldownTurns,SkillDurationTurns=spec.SkillDurationTurns,SkillSecondaryPower=spec.SkillSecondaryPower,SkillChainToNextEnemy=spec.SkillChainToNextEnemy,SkillChainDamageRatio=spec.SkillChainDamageRatio,SkillTargetRule=spec.SkillTargetRule,SignatureSkill=ally && spec.Definition != null ? spec.Definition.SignatureSkill : null,Definition=spec.Definition,IsAlly=ally,IsBoss=isBoss,Lane=lane};", 1)
battle = battle.replace(
    "else if(action==\"skill\")\n            {",
    "else if(action==\"skill\" && !string.IsNullOrEmpty(active.SkillEffect))\n            {\n                if(active.Cooldown>0)\n                {\n                    WriteLog(active.SkillName+\" — COOLDOWN: \"+active.Cooldown+\".\");\n                    RefreshHud();\n                    return;\n                }\n                if (!ExecuteCatalogAbility(active, target)) { RefreshHud(); return; }\n            }\n            else if(action==\"skill\")\n            {", 1)
select_enemy_block = """        public void SelectEnemy(int lane)
        {
            if(!battleStarted||battleOver||paused||enemyTurnPending||active==null||!active.IsAlly)return;
            ClearTargetSelection();
            selectedTarget=enemies.FirstOrDefault(x=>x.Lane==lane&&x.Alive);
            if(selectedTarget!=null)
            {
                if(targetMarkers.TryGetValue(selectedTarget,out var marker))marker.SetActive(true);
                RefreshHud();WriteLog("Target selected: "+selectedTarget.Name+".");
            }
        }
"""
select_enemy_with_ally = select_enemy_block + """        public void SelectAlly(int lane)
        {
            if(!battleStarted||battleOver||paused||enemyTurnPending||active==null||!active.IsAlly)return;
            ClearTargetSelection();
            selectedTarget=allies.FirstOrDefault(x=>x.Lane==lane&&x.Alive);
            if(selectedTarget!=null)
            {
                if(targetMarkers.TryGetValue(selectedTarget,out var marker))marker.SetActive(true);
                RefreshHud();WriteLog("Ally selected: "+selectedTarget.Name+".");
            }
        }
"""
if "public void SelectAlly(int lane)" not in battle:
    if select_enemy_block not in battle:
        raise SystemExit("BattlePrototype enemy target selection block is missing")
    battle = battle.replace(select_enemy_block, select_enemy_with_ally, 1)

attack_target_line = "var target=selectedTarget!=null&&selectedTarget.Alive?selectedTarget:enemies.FirstOrDefault(x=>x.Alive);"
friendly_fire_guard = 'if (action == "attack" && (target == null || target.IsAlly))'
friendly_fire_guard_compact = 'if(action=="attack" && (target==null || target.IsAlly))'
if friendly_fire_guard not in battle and friendly_fire_guard_compact not in battle:
    if attack_target_line not in battle:
        raise SystemExit("BattlePrototype player target resolution line is missing")
    battle = battle.replace(attack_target_line, attack_target_line + '\n            if(action=="attack" && (target==null || target.IsAlly)) target=enemies.FirstOrDefault(x=>x.Alive);', 1)
battle = battle.replace(
    "private void OnMouseDown(){if(!isAlly&&battle!=null)battle.SelectEnemy(lane);}",
    "private void OnMouseDown(){if(battle==null)return;if(isAlly)battle.SelectAlly(lane);else battle.SelectEnemy(lane);}", 1)

battle = battle.replace(
    r'''            if(!ally)
            {
                var marker=GameObject.CreatePrimitive(PrimitiveType.Cylinder);
                marker.name="Target Marker";marker.transform.SetParent(root.transform,false);
                marker.transform.localPosition=new Vector3(0,-.015f,0);
                marker.transform.localScale=new Vector3(1.45f,.018f,1.15f);
                SetMaterial(marker,new Color(.12f,1f,.72f));
                Destroy(marker.GetComponent<Collider>());marker.SetActive(false);
                targetMarkers[unit]=marker;
            }''',
    r'''            {
                var marker=GameObject.CreatePrimitive(PrimitiveType.Cylinder);
                marker.name=ally ? "Ally Target Marker" : "Enemy Target Marker";marker.transform.SetParent(root.transform,false);
                marker.transform.localPosition=new Vector3(0,-.015f,0);
                marker.transform.localScale=new Vector3(1.45f,.018f,1.15f);
                SetMaterial(marker,ally ? new Color(.22f,.72f,1f) : new Color(.12f,1f,.72f));
                Destroy(marker.GetComponent<Collider>());marker.SetActive(false);
                targetMarkers[unit]=marker;
            }''', 1)

battle = battle.replace(
    r'''            if (freeze) target.FreezeTurns = Mathf.Max(1, duration);
            else target.StunTurns = Mathf.Max(1, duration);
            if (target.IsBoss) target.BossControlCooldown = 2;
            WriteLog(target.Name + (freeze ? " is frozen for one turn." : " is stunned for one turn."));''',
    r'''            int appliedDuration = Mathf.Max(1, duration);
            if (freeze) target.FreezeTurns = appliedDuration;
            else target.StunTurns = appliedDuration;
            if (target.IsBoss) target.BossControlCooldown = 2;
            string durationLabel = appliedDuration == 1 ? " turn." : " turns.";
            WriteLog(target.Name + (freeze ? " is frozen for " : " is stunned for ") +
                appliedDuration + durationLabel);''',
    1)

battle = battle.replace(
    "        private void ApplyPlayerControl(Combatant target, bool freeze, int duration = 1)",
    r'''        private sealed class BattleAbilityContext : IAbilityExecutionContext
        {
            private readonly BattlePrototype owner;
            public BattleAbilityContext(BattlePrototype battle) { owner=battle; }
            public bool TryReserve(AbilityResource resource, int amount, out object reservation)
            { reservation=null; return resource==AbilityResource.None && amount==0; }
            public void CommitReservation(object reservation) { }
            public void CancelReservation(object reservation) { }
            public bool TryResolveTargets(AbilityTargetRule rule, object casterObject, object selectedObject,
                IList<object> allyObjects, IList<object> enemyObjects, int maxTargets, out IList<object> targets)
            {
                targets=new List<object>();
                var caster=casterObject as Combatant;
                var selected=selectedObject as Combatant;
                if(caster==null || !caster.Alive || maxTargets<1) return false;
                Combatant resolved=null;
                switch(rule)
                {
                    case AbilityTargetRule.EnemySingle:
                        resolved=selected!=null && selected.Alive && !selected.IsAlly ? selected : owner.enemies.FirstOrDefault(x=>x.Alive);
                        break;
                    case AbilityTargetRule.AllyLowestHpRatio:
                        resolved=owner.allies.Where(x=>x.Alive && x.Hp<x.MaxHp).OrderBy(x=>(float)x.Hp/x.MaxHp).FirstOrDefault();
                        break;
                    case AbilityTargetRule.SelfOrAlly:
                        resolved=selected!=null && selected.Alive && selected.IsAlly ? selected : caster;
                        break;
                    default: return false;
                }
                if(resolved==null) return false;
                targets.Add(resolved);
                return true;
            }
            public bool TryApply(AbilityEffect effect, object casterObject, object targetObject, float power,
                float secondaryPower, int durationTurns, bool chainToNextTarget, float chainPowerRatio)
            {
                var caster=casterObject as Combatant;
                var target=targetObject as Combatant;
                if(caster==null || target==null || !caster.Alive || !target.Alive) return false;
                return owner.ApplyAbilityEffect(caster,target,effect,power,secondaryPower,durationTurns,chainToNextTarget,chainPowerRatio);
            }
            public void Log(string message) { owner.WriteLog(message); }
        }

        private bool ExecuteCatalogAbility(Combatant caster, Combatant selected)
        {
            if(caster==null || string.IsNullOrEmpty(caster.SkillEffect)) return false;
            string abilityId=(string.IsNullOrEmpty(caster.CreatureId)?caster.Name:caster.CreatureId)+".signature";
            AbilityDefinition definition=AbilityDefinition.FromLegacySignatureSkill(
                abilityId,caster.SkillName,caster.SkillEffect,caster.SkillPower,caster.SkillCooldownTurns,
                caster.SkillTargetRule,caster.SkillDurationTurns,caster.SkillSecondaryPower,
                caster.SkillChainToNextEnemy,caster.SkillChainDamageRatio);
            string error=null;
            if(definition==null || !definition.IsValid(out error))
            {
                WriteLog("ABILITY REJECTED: "+(error ?? "invalid legacy signature mapping"));
                return false;
            }
            if(caster.AbilityState==null) caster.AbilityState=new AbilityRuntimeState(definition.Id);
            var request=new AbilityExecutionRequest
            {
                Definition=definition, Caster=caster, SelectedTarget=selected,
                Allies=allies.Cast<object>().ToList(), Enemies=enemies.Cast<object>().ToList(),
                RuntimeState=caster.AbilityState
            };
            bool success=AbilityExecutor.TryExecute(request,new BattleAbilityContext(this));
            if(success) caster.Cooldown=caster.AbilityState.CooldownRemaining;
            return success;
        }

        private bool ApplyAbilityEffect(Combatant caster, Combatant target, AbilityEffect effect,
            float power, float secondaryPower, int durationTurns, bool chainToNextTarget, float chainPowerRatio)
        {
            if(caster==null || target==null || !caster.Alive || !target.Alive ||
                float.IsNaN(power) || float.IsInfinity(power) || power<0f ||
                float.IsNaN(secondaryPower) || float.IsInfinity(secondaryPower) || secondaryPower<0f)
                return false;

            int duration=Mathf.Max(1,durationTurns);
            switch(effect)
            {
                case AbilityEffect.Heal:
                {
                    if(!target.IsAlly || target.Hp>=target.MaxHp) return false;
                    int restored=Mathf.Min(target.MaxHp-target.Hp,Mathf.Max(1,Mathf.RoundToInt(target.MaxHp*power)));
                    target.Hp+=restored;
                    UpdateHealthBar(target);
                    if(visuals.ContainsKey(target))
                    {
                        SpawnRecoveryNumber(visuals[target].transform.position+Vector3.up*1.8f,"+"+restored+" HP",new Color(.3f,1f,.48f));
                        SpawnImpact(visuals[target].transform.position,new Color(.3f,1f,.48f));
                    }
                    WriteLog(caster.Name+" uses "+caster.SkillName+" — "+target.Name+" restores "+restored+" HP.");
                    return true;
                }
                case AbilityEffect.Shield:
                {
                    if(!target.IsAlly) return false;
                    int cap=Mathf.Max(1,target.MaxHp/2), before=target.Shield;
                    target.Shield=Mathf.Min(cap,target.Shield+Mathf.Max(1,Mathf.RoundToInt(target.MaxHp*power)));
                    if(target.Shield==before) return false;
                    int gained=target.Shield-before;
                    if(visuals.ContainsKey(target))
                    {
                        SpawnRecoveryNumber(visuals[target].transform.position+Vector3.up*1.8f,"+"+gained+" SHIELD",new Color(1f,.78f,.28f));
                        SpawnImpact(visuals[target].transform.position,new Color(1f,.72f,.24f));
                    }
                    WriteLog(caster.Name+" uses "+caster.SkillName+" — "+target.Name+" gains "+gained+" SHIELD.");
                    return true;
                }
                case AbilityEffect.BuffAttack:
                {
                    if(!target.IsAlly) return false;
                    int bonus=Mathf.Max(1,Mathf.RoundToInt(target.Attack*power));
                    if(target.BuffTurns>0) target.Attack=Mathf.Max(1,target.Attack-target.BuffAttackBonus);
                    target.BuffAttackBonus=bonus; target.BuffTurns=duration; target.Attack+=bonus;
                    if(visuals.ContainsKey(target))
                    {
                        SpawnRecoveryNumber(visuals[target].transform.position+Vector3.up*1.8f,"+"+bonus+" ATK",new Color(.35f,1f,.55f));
                        SpawnImpact(visuals[target].transform.position,new Color(.25f,1f,.45f));
                    }
                    WriteLog(caster.Name+" uses "+caster.SkillName+" — "+target.Name+" gains +"+bonus+" ATK for "+duration+" turns.");
                    return true;
                }
                case AbilityEffect.Cleanse:
                {
                    if(!target.IsAlly) return false;
                    bool hadNegative=target.BurnTurns>0 || target.StunTurns>0 || target.FreezeTurns>0;
                    if(!hadNegative) return false;
                    target.BurnTurns=0; target.BurnDamage=0; target.StunTurns=0; target.FreezeTurns=0;
                    if(visuals.ContainsKey(target)) SpawnImpact(visuals[target].transform.position,new Color(.25f,1f,.55f));
                    WriteLog(caster.Name+" uses "+caster.SkillName+" and cleanses "+target.Name+".");
                    return true;
                }
                case AbilityEffect.Damage:
                case AbilityEffect.ApplyBurn:
                case AbilityEffect.Freeze:
                case AbilityEffect.Stun:
                {
                    if(target.IsAlly) return false;
                    int damage=Mathf.Max(1,Mathf.RoundToInt(caster.Attack*power));
                    DealDamage(caster,target,damage,"uses "+caster.SkillName+" on");
                    if(target.Alive && effect==AbilityEffect.ApplyBurn)
                    {
                        target.BurnTurns=duration;
                        target.BurnDamage=Mathf.Max(1,Mathf.RoundToInt(secondaryPower));
                        WriteLog(target.Name+" is burning for "+duration+" turns ("+target.BurnDamage+" damage per tick).");
                    }
                    else if(target.Alive && effect==AbilityEffect.Freeze) ApplyPlayerControl(target,true,duration);
                    else if(target.Alive && effect==AbilityEffect.Stun) ApplyPlayerControl(target,false,duration);

                    if(chainToNextTarget && (effect==AbilityEffect.Damage || effect==AbilityEffect.Stun || effect==AbilityEffect.Freeze || effect==AbilityEffect.ApplyBurn))
                    {
                        Combatant chained=enemies.Where(x=>x.Alive && x!=target).OrderBy(x=>x.Hp).FirstOrDefault();
                        if(chained!=null)
                        {
                            int chainDamage=Mathf.Max(1,Mathf.RoundToInt(damage*Mathf.Clamp01(chainPowerRatio)));
                            DealDamage(caster,chained,chainDamage,"chains "+caster.SkillName+" into");
                            if(chained.Alive && effect==AbilityEffect.Stun) ApplyPlayerControl(chained,false,duration);
                            else if(chained.Alive && effect==AbilityEffect.Freeze) ApplyPlayerControl(chained,true,duration);
                            else if(chained.Alive && effect==AbilityEffect.ApplyBurn)
                            {
                                chained.BurnTurns=duration;
                                chained.BurnDamage=Mathf.Max(1,Mathf.RoundToInt(secondaryPower));
                                WriteLog(chained.Name+" is burning for "+duration+" turns ("+chained.BurnDamage+" damage per tick).");
                            }
                        }
                    }
                    return true;
                }
                default: return false;
            }
        }

        private bool ApplyCatalogSignatureSkill(Combatant caster, Combatant selected)
        {
            string effect=(caster.SkillEffect ?? "Damage").Trim().ToLowerInvariant();
            string targetRule=(caster.SkillTargetRule ?? "EnemySingle").Trim();
            float scale=Mathf.Max(.05f,caster.SkillPower);
            bool targetRuleSupported =
                (effect=="heal" && targetRule=="AllyLowestHpRatio") ||
                ((effect=="shield" || effect=="buff" || effect=="cleanse") && targetRule=="SelfOrAlly") ||
                ((effect=="damage" || effect=="applyburn" || effect=="freeze" || effect=="stun") && targetRule=="EnemySingle");
            if(!targetRuleSupported)
            {
                WriteLog(caster.SkillName+" — UNSUPPORTED TARGET RULE: "+targetRule);
                return false;
            }
            if(effect=="heal")
            {
                Combatant wounded=allies.Where(x=>x.Alive && x.Hp<x.MaxHp).OrderBy(x=>(float)x.Hp/x.MaxHp).FirstOrDefault();
                if(wounded==null){WriteLog(caster.SkillName+" — ALL ALLIES ARE HEALTHY.");return false;}
                int restored=Mathf.Min(wounded.MaxHp-wounded.Hp,Mathf.Max(1,Mathf.RoundToInt(wounded.MaxHp*scale)));
                wounded.Hp+=restored; UpdateHealthBar(wounded);
                if(visuals.ContainsKey(wounded)) SpawnRecoveryNumber(visuals[wounded].transform.position+Vector3.up*1.8f,"+"+restored+" HP",new Color(.3f,1f,.48f));
                WriteLog(caster.Name+" uses "+caster.SkillName+" — "+wounded.Name+" restores "+restored+" HP."); return true;
            }
            Combatant allyTarget = targetRule=="SelfOrAlly" && selected!=null && selected.Alive && selected.IsAlly ? selected : caster;
            if(effect=="shield")
            {
                int cap=Mathf.Max(1,allyTarget.MaxHp/2); int before=allyTarget.Shield;
                allyTarget.Shield=Mathf.Min(cap,allyTarget.Shield+Mathf.Max(1,Mathf.RoundToInt(allyTarget.MaxHp*scale)));
                if(allyTarget.Shield==before){WriteLog(caster.SkillName+" — SHIELD IS ALREADY FULL.");return false;}
                int gained=allyTarget.Shield-before;
                if(visuals.ContainsKey(allyTarget))
                {
                    SpawnRecoveryNumber(visuals[allyTarget].transform.position+Vector3.up*1.8f,"+"+gained+" SHIELD",new Color(1f,.78f,.28f));
                    SpawnImpact(visuals[allyTarget].transform.position,new Color(1f,.72f,.24f));
                }
                WriteLog(caster.Name+" uses "+caster.SkillName+" — "+allyTarget.Name+" gains "+gained+" SHIELD."); return true;
            }
            if(effect=="buff")
            {
                int duration=Mathf.Max(1,caster.SkillDurationTurns>0?caster.SkillDurationTurns:3);
                int bonus=Mathf.Max(1,Mathf.RoundToInt(allyTarget.Attack*scale));
                if(allyTarget.BuffTurns>0) allyTarget.Attack-=allyTarget.BuffAttackBonus;
                allyTarget.BuffAttackBonus=bonus; allyTarget.BuffTurns=duration; allyTarget.Attack+=bonus;
                if(visuals.ContainsKey(allyTarget))
                {
                    SpawnRecoveryNumber(visuals[allyTarget].transform.position+Vector3.up*1.8f,"+"+bonus+" ATK",new Color(.35f,1f,.55f));
                    SpawnImpact(visuals[allyTarget].transform.position,new Color(.25f,1f,.45f));
                }
                WriteLog(caster.Name+" uses "+caster.SkillName+" — "+allyTarget.Name+" gains +"+bonus+" ATK for "+duration+" turns."); return true;
            }
            if(effect=="cleanse")
            {
                bool hadNegative=allyTarget.BurnTurns>0 || allyTarget.StunTurns>0 || allyTarget.FreezeTurns>0;
                if(!hadNegative){WriteLog(caster.SkillName+" — "+allyTarget.Name+" has no negative effects.");return false;}
                allyTarget.BurnTurns=0; allyTarget.BurnDamage=0; allyTarget.StunTurns=0; allyTarget.FreezeTurns=0;
                if(visuals.ContainsKey(allyTarget)) SpawnImpact(visuals[allyTarget].transform.position,new Color(.25f,1f,.55f));
                WriteLog(caster.Name+" uses "+caster.SkillName+" and cleanses "+allyTarget.Name+"."); return true;
            }
            if(effect!="damage" && effect!="applyburn" && effect!="freeze" && effect!="stun")
            { WriteLog(caster.SkillName+" — UNSUPPORTED SKILL EFFECT: "+caster.SkillEffect); return false; }

            Combatant enemyTarget=selected!=null && selected.Alive && !selected.IsAlly ? selected : enemies.FirstOrDefault(x=>x.Alive);
            if(enemyTarget==null) return false;
            int damage=Mathf.Max(1,Mathf.RoundToInt(caster.Attack*scale));
            DealDamage(caster,enemyTarget,damage,"uses "+caster.SkillName+" on");
            if(!enemyTarget.Alive) return true;

            int durationTurns=Mathf.Max(1,caster.SkillDurationTurns);
            if(effect=="applyburn")
            {
                enemyTarget.BurnTurns=durationTurns;
                enemyTarget.BurnDamage=Mathf.Max(1,caster.SkillSecondaryPower);
                WriteLog(enemyTarget.Name+" is burning for "+durationTurns+" turns ("+enemyTarget.BurnDamage+" damage per tick).");
            }
            else if(effect=="freeze")
                ApplyPlayerControl(enemyTarget,true,durationTurns);
            else if(effect=="stun")
            {
                ApplyPlayerControl(enemyTarget,false,durationTurns);
                if(caster.SkillChainToNextEnemy)
                {
                    Combatant chained=enemies.Where(x=>x.Alive && x!=enemyTarget).OrderBy(x=>x.Hp).FirstOrDefault();
                    if(chained!=null)
                    {
                        int chainPower=Mathf.Max(1,Mathf.RoundToInt(damage*Mathf.Clamp01(caster.SkillChainDamageRatio)));
                        DealDamage(caster,chained,chainPower,"chains "+caster.SkillName+" into");
                        if(chained.Alive) ApplyPlayerControl(chained,false,durationTurns);
                    }
                }
            }
            return true;
        }

        private void ApplyPlayerControl(Combatant target, bool freeze, int duration = 1)''',
    1)

battle = battle.replace(
    "            if (unit.Defending) states.Add(\"GUARD\");",
    "            if (unit.BuffTurns > 0) states.Add(\"BUFF \" + unit.BuffTurns);\n            if (unit.Defending) states.Add(\"GUARD\");", 1)
battle = battle.replace(
    "            if(active.Cooldown>0)active.Cooldown--;",
    "            if(active.AbilityState!=null){active.AbilityState.TickTurn();active.Cooldown=active.AbilityState.CooldownRemaining;}else if(active.Cooldown>0)active.Cooldown--;", 1)
battle = battle.replace(
    "            if(active.Cooldown>0)active.Cooldown--;\n            if(active.AbilityState!=null)active.AbilityState.TickTurn();",
    "            if(active.AbilityState!=null){active.AbilityState.TickTurn();active.Cooldown=active.AbilityState.CooldownRemaining;}else if(active.Cooldown>0)active.Cooldown--;\n            if(active.BuffTurns>0 && --active.BuffTurns==0){active.Attack=Mathf.Max(1,active.Attack-active.BuffAttackBonus);active.BuffAttackBonus=0;}", 1)
battle = battle.replace(
    "        private string SkillName(string guardian)\n        {\n            if (active != null && active.Name == guardian &&\n                active.SignatureSkill != null && !string.IsNullOrEmpty(active.SignatureSkill.DisplayName))\n                return active.SignatureSkill.DisplayName;\n            switch (guardian)",
    "        private string SkillName(string guardian)\n        {\n            if(active!=null && active.Name==guardian && !string.IsNullOrEmpty(active.SkillName)) return active.SkillName;\n            if (active != null && active.Name == guardian && active.SignatureSkill != null && !string.IsNullOrEmpty(active.SignatureSkill.DisplayName)) return active.SignatureSkill.DisplayName;\n            switch (guardian)", 1)


# Do not silently substitute the legacy five-fighter roster when the player's assigned squad exists but is invalid.
battle = battle.replace("        private bool battleStarted;", "        private bool battleStarted;\n        private string squadBuildError;", 1)
battle = battle.replace(
    "        private void StartRound()\n        {",
    """        private void StartRound()
        {
            if (allies.Count == 0 || enemies.Count == 0)
            {
                battleStarted = false;
                battleOver = false;
                if (pauseButton != null) pauseButton.gameObject.SetActive(false);
                if (shopButton != null) shopButton.gameObject.SetActive(true);
                if (collectionButton != null) collectionButton.gameObject.SetActive(true);
                ShowStageSelection();
                WriteLog(allies.Count == 0
                    ? (string.IsNullOrEmpty(squadBuildError) ? "ОТРЯД НЕ ГОТОВ: проверьте назначенных бойцов и их навыки в коллекции." : squadBuildError)
                    : "НЕ УДАЛОСЬ СОЗДАТЬ ПРОТИВНИКОВ ДЛЯ ЭТОГО ЭТАПА.");
                return;
            }""",
    1)
if "if (allies.Count == 0 || enemies.Count == 0)" not in battle:
    raise SystemExit("Battle round safety guard was not inserted")

old_build_combatants = """        private void BuildCombatants()
        {
            for (int i = 0; i < PlayerRoster.Length; i++)
                allies.Add(CreateCombatant(PlayerRoster[i], true, i));

            string[] enemyIds = currentStage != null ? currentStage.EnemyIds : new[] { "CINDER", "MOSS", "BASALT", "GLACIER", "SPARK" };
            for (int i = 0; i < enemyIds.Length; i++)
            {
                var enemySpec = EnemyRoster.FirstOrDefault(x => x.Name == enemyIds[i]);
                if (enemySpec != null)
                    enemies.Add(CreateCombatant(enemySpec, false, i));
            }
        }
"""
new_build_combatants = """        private void BuildCombatants()
        {
            var owned = CollectionRosterService.GetAll();
            var definitionById = Resources.LoadAll<CreatureDefinition>("GLIKA/Creatures")
                .Where(x => x != null && !string.IsNullOrEmpty(x.CreatureId))
                .GroupBy(x => x.CreatureId, StringComparer.Ordinal)
                .ToDictionary(x => x.Key, x => x.First(), StringComparer.Ordinal);
            var squadSlots = SquadRosterService.GetSlots();
            bool hasAssignedSquad = squadSlots.Any(x => !string.IsNullOrEmpty(x));
            int allyIndex = 0;
            int assignedCount = 0;
            int invalidCount = 0;
            squadBuildError = null;
            foreach (string instanceId in squadSlots)
            {
                if (string.IsNullOrEmpty(instanceId)) continue;
                assignedCount++;
                var instance = owned.FirstOrDefault(x => x.InstanceId == instanceId);
                if (instance == null)
                {
                    invalidCount++;
                    if (string.IsNullOrEmpty(squadBuildError)) squadBuildError = "ОТРЯД НЕ ГОТОВ: один из назначенных бойцов отсутствует в коллекции. Проверьте состав.";
                    continue;
                }
                if (!SummonService.TryGetCreatureStats(instance.CreatureId, out int hp, out int attack, out int defense, out int speed, out string element))
                {
                    invalidCount++;
                    if (string.IsNullOrEmpty(squadBuildError)) squadBuildError = "ОТРЯД НЕ ГОТОВ: для одного из бойцов нет корректных характеристик в каталоге.";
                    continue;
                }
                float starMultiplier = CollectionRosterService.GetStarStatMultiplier(instanceId);
                hp = Mathf.Max(1, Mathf.RoundToInt(hp * starMultiplier));
                attack = Mathf.Max(1, Mathf.RoundToInt(attack * starMultiplier));
                defense = Mathf.Max(1, Mathf.RoundToInt(defense * starMultiplier));
                string name = SummonService.GetCreatureName(instance.CreatureId);
                if (!SummonService.TryGetCreatureSkillData(instance.CreatureId, out string skillName, out string skillEffect, out float skillPower, out int skillCooldown, out string skillTarget, out int skillDuration, out int skillSecondaryPower, out bool skillChain, out float skillChainRatio))
                {
                    invalidCount++;
                    if (string.IsNullOrEmpty(squadBuildError)) squadBuildError = "ОТРЯД НЕ ГОТОВ: у одного из бойцов отсутствует корректный навык. Проверьте каталог существ.";
                    Debug.LogError("[GLIKA] Missing or invalid signature skill for creature " + instance.CreatureId + ". Assigned squad was rejected.");
                    continue;
                }
                definitionById.TryGetValue(instance.CreatureId, out var creatureDefinition);
                if (creatureDefinition == null)
                    Debug.LogWarning("[GLIKA] No CreatureDefinition asset for " + instance.CreatureId + "; legacy catalog skill data will be used.");
                var spec = new CreatureSpec(name, element.ToUpperInvariant(), hp, attack, defense, speed,
                    SummonedElementColor(element), skillName, skillEffect, skillPower, skillCooldown, skillTarget,
                    skillDuration, skillSecondaryPower, skillChain, skillChainRatio, instance.Level,
                    instance.CreatureId, instance.InstanceId, creatureDefinition);
                allies.Add(CreateCombatant(spec, true, allyIndex++));
            }
            if (assignedCount > 0 && (invalidCount > 0 || allies.Count != assignedCount))
            {
                allies.Clear();
                if (string.IsNullOrEmpty(squadBuildError)) squadBuildError = "ОТРЯД НЕ ГОТОВ: не удалось проверить всех назначенных бойцов. Проверьте состав и повторите попытку.";
            }
            // If no collection squad is assigned, use the authored ScriptableObject starter roster.
            if (allyIndex == 0 && !hasAssignedSquad)
            {
                var starterDefinitions = Resources.LoadAll<CreatureDefinition>("GLIKA/Creatures");
                var starterById = new Dictionary<string, CreatureDefinition>(StringComparer.Ordinal);
                foreach (var definition in starterDefinitions)
                    if (definition != null && !string.IsNullOrEmpty(definition.CreatureId) && !starterById.ContainsKey(definition.CreatureId))
                        starterById.Add(definition.CreatureId, definition);
                bool hasCompleteStarter = PlayerRoster.All(x => starterById.ContainsKey(x.Name));
                if (hasCompleteStarter)
                {
                    for (int i = 0; i < PlayerRoster.Length; i++)
                    {
                        var definition = starterById[PlayerRoster[i].Name];
                        var starterSpec = new CreatureSpec(definition.DisplayName, definition.Element.ToString().ToUpperInvariant(),
                            definition.MaxHealth, definition.Attack, definition.Defense, definition.Speed, definition.AccentColor,
                            definition: definition);
                        allies.Add(CreateCombatant(starterSpec, true, i));
                    }
                }
                else
                {
                    for (int i = 0; i < PlayerRoster.Length; i++) allies.Add(CreateCombatant(PlayerRoster[i], true, i));
                }
            }

            string[] enemyIds = currentStage != null ? currentStage.EnemyIds : new[] { "CINDER", "MOSS", "BASALT", "GLACIER", "SPARK" };
            for (int i = 0; i < enemyIds.Length; i++)
            {
                var enemySpec = EnemyRoster.FirstOrDefault(x => x.Name == enemyIds[i]);
                if (enemySpec != null) enemies.Add(CreateCombatant(enemySpec, false, i));
            }
        }

        private Color SummonedElementColor(string element)
        {
            switch ((element ?? string.Empty).ToUpperInvariant())
            {
                case "FIRE": return new Color(1f,.30f,.12f);
                case "NATURE": return new Color(.25f,.82f,.38f);
                case "EARTH": return new Color(.66f,.48f,.28f);
                case "ICE": return new Color(.32f,.78f,1f);
                case "ELECTRIC": return new Color(1f,.86f,.22f);
                default: return new Color(.55f,.65f,.7f);
            }
        }
"""
if old_build_combatants in battle:
    battle = battle.replace(old_build_combatants, new_build_combatants, 1)
else:
    build_start = battle.find("        private void BuildCombatants()")
    build_end = battle.find("        private Combatant CreateCombatant", build_start)
    if build_start < 0 or build_end < 0:
        raise SystemExit("BattlePrototype BuildCombatants replacement points are missing")
    battle = battle[:build_start] + new_build_combatants + "\n" + battle[build_end:]

if "string[] partyIds = allies.Select(x => x.Name).ToArray();" not in battle:
    raise SystemExit("BattlePrototype party ID save point missing")
battle = battle.replace(
    "string[] partyIds = allies.Select(x => x.Name).ToArray();",
    "string[] partyIds = allies.Select(x => string.IsNullOrEmpty(x.CreatureId) ? x.Name : x.CreatureId).ToArray();", 1)
battle = battle.replace(
    "CampaignProgress.GetEquippedEquipment(spec.Name)",
    "(!string.IsNullOrEmpty(spec.InstanceId) ? CampaignProgress.GetEquippedEquipmentForInstance(spec.InstanceId) : CampaignProgress.GetEquippedEquipment(spec.CreatureId ?? spec.Name))", 1)
battle = battle.replace(
    "CampaignProgress.GetCreatureHealthPermille(spec.Name)",
    "(!string.IsNullOrEmpty(spec.InstanceId) ? CollectionRosterService.GetHealthPermille(spec.InstanceId) : CampaignProgress.GetCreatureHealthPermille(spec.CreatureId ?? spec.Name))", 1)

battle = battle.replace(
    "bool saved = currentStage != null && CampaignProgress.RecordVictory(\n                        currentStage.StageNumber, currentStage.GoldReward, currentStage.ExperienceReward,\n                        partyIds, partyHp, partyMaxHp);",
    "bool healthSaved = CollectionRosterService.SaveSquadHealth(\n                        allies.Select(x => x.InstanceId).ToArray(), allies.Select(x => x.Hp).ToArray(), allies.Select(x => x.MaxHp).ToArray());\n                    if (!healthSaved) Debug.LogWarning(\"[GLIKA] Could not persist per-instance squad health.\");\n                    bool saved = currentStage != null && CampaignProgress.RecordVictory(\n                        currentStage.StageNumber, currentStage.GoldReward, currentStage.ExperienceReward,\n                        partyIds, partyHp, partyMaxHp);\n                    if (saved && firstClear) CollectionRosterService.GrantSquadExperience(currentStage.ExperienceReward);", 1)
start_marker = '            WriteLog("CHOOSE A CAMPAIGN STAGE TO BEGIN THE SUMMONING.");'
starter_startup = """            string startupMessage = "CHOOSE A CAMPAIGN STAGE TO BEGIN THE SUMMONING.";
            if (!CollectionRosterService.StarterRewardClaimed)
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
for required in ("CollectionRosterPanel", "rosterPanel.Initialize", "ApplyCatalogSignatureSkill",
                 "TryGetCreatureSkillData", "CollectionRosterService.GetAll()", "SquadRosterService.GetSlots",
                 "GrantSquadExperience", "BuffAttackBonus", "targetRule", "firstClear",
                 "definitionById.TryGetValue(instance.CreatureId, out var creatureDefinition)",
                 "instance.InstanceId, creatureDefinition)"):
    if battle.count("CollectionRosterService.GrantSquadExperience") != 1:
        raise SystemExit("Squad experience must be awarded exactly once per first clear")
    if required not in battle:
        raise SystemExit("Generated BattlePrototype integration is missing: " + required)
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
    "    public sealed class EquippedItemData { public string CreatureId; public string ItemId; }",
    "    public sealed class EquippedItemData { public string CreatureId; public string InstanceId; public string ItemId; }",
    "instance-bound equipment data model")

campaign = replace_once(campaign,
    "                if (item != null && !string.IsNullOrEmpty(item.Id)) validItems.Add(item.Id);",
    "                if (item != null && !string.IsNullOrEmpty(item.Id)) validItems.Add(item.Id);\n            validItems.Add(\"BASIC_SUMMON_SCROLL\");\n            validItems.Add(\"RARE_SUMMON_SCROLL\");\n            validItems.Add(\"LEGENDARY_SUMMON_SCROLL\");",
    "basic summon scroll inventory normalization")

campaign = replace_once(campaign,
    "    [Serializable]\n    public sealed class InventoryItemData",
    "    [Serializable]\n    public sealed class OwnedCreatureData\n    {\n        public string CreatureId;\n        public string Rarity;\n        public long AcquiredUtcTicks;\n    }\n\n    [Serializable]\n    public sealed class InventoryItemData",
    "owned data model")
campaign = replace_once(campaign, "public int SaveVersion = 3;", "public int SaveVersion = 5;", "save version")
campaign = replace_once(campaign,
    "        public CreatureHealthData[] CreatureHealth = Array.Empty<CreatureHealthData>();",
    "        public CreatureHealthData[] CreatureHealth = Array.Empty<CreatureHealthData>();\n        public OwnedCreatureData[] OwnedCreatures = Array.Empty<OwnedCreatureData>();\n        public bool StarterRareRewardClaimed;",
    "collection fields")
campaign = replace_once(campaign,
    "            if (loaded.SaveVersion != 3) return;\n",
    "            if (loaded.SaveVersion == 3)\n            {\n                loaded.OwnedCreatures = Array.Empty<OwnedCreatureData>();\n                loaded.StarterRareRewardClaimed = false;\n                loaded.SaveVersion = 4;\n            }\n            if (loaded.SaveVersion == 4) loaded.SaveVersion = 5;\n            if (loaded.SaveVersion != 5) return;\n",
    "save migration")
campaign = replace_once(campaign,
    "            if (loaded.CreatureHealth == null) loaded.CreatureHealth = Array.Empty<CreatureHealthData>();",
    "            if (loaded.CreatureHealth == null) loaded.CreatureHealth = Array.Empty<CreatureHealthData>();\n            if (loaded.OwnedCreatures == null) loaded.OwnedCreatures = Array.Empty<OwnedCreatureData>();",
    "collection null guard")
campaign = replace_once(campaign,
    "(loaded.SaveVersion != 1 && loaded.SaveVersion != 2 && loaded.SaveVersion != 3)",
    "(loaded.SaveVersion != 1 && loaded.SaveVersion != 2 && loaded.SaveVersion != 3 && loaded.SaveVersion != 4 && loaded.SaveVersion != 5)",
    "save reader versions")
campaign = replace_once(campaign,
    "            data.CreatureHealth = savedHealth.ToArray();\n        }",
    "            data.CreatureHealth = savedHealth.ToArray();\n\n            var owned = new System.Collections.Generic.List<OwnedCreatureData>();\n            var ownedIds = new System.Collections.Generic.HashSet<string>();\n            foreach (var entry in data.OwnedCreatures ?? Array.Empty<OwnedCreatureData>())\n            {\n                if (entry == null || string.IsNullOrEmpty(entry.CreatureId) || !entry.CreatureId.StartsWith(\"GLK-\", StringComparison.Ordinal) || entry.CreatureId.Length > 40 || ownedIds.Contains(entry.CreatureId)) continue;\n                ownedIds.Add(entry.CreatureId);\n                owned.Add(entry);\n            }\n            data.OwnedCreatures = owned.ToArray();\n        }",
    "owned collection normalization")
collection_api = """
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

"""
campaign = replace_once(campaign,
    "        private static bool IsKnownCreature(string creatureId)\n        {\n            switch (creatureId)",
    "        private static bool IsKnownCreature(string creatureId)\n        {\n            if (!string.IsNullOrEmpty(creatureId) && creatureId.StartsWith(\"GLK-\", StringComparison.Ordinal))\n                return SummonService.TryGetCreatureStats(creatureId, out int hp, out int attack, out int defense, out int speed, out string element);\n            switch (creatureId)",
    "catalog creature health IDs")


collection_api += """
        public static bool IsEquipmentEquippedByAnotherInstance(string itemId, string instanceId)
        {
            EnsureLoaded();
            return Array.Exists(current.EquippedItems, x => x != null && x.ItemId == itemId &&
                x.InstanceId != instanceId);
        }

        public static EquipmentDefinition GetEquippedEquipmentForInstance(string instanceId)
        {
            EnsureLoaded();
            if (string.IsNullOrEmpty(instanceId)) return null;
            var entry = Array.Find(current.EquippedItems, x => x != null && x.InstanceId == instanceId);
            return entry == null ? null : EquipmentCatalog.Get(entry.ItemId);
        }

        public static bool EquipEquipmentForInstance(string instanceId, string creatureId, string itemId)
        {
            EnsureLoaded();
            if (string.IsNullOrEmpty(instanceId) || instanceId.Length > 64 ||
                !IsKnownCreature(creatureId) || EquipmentCatalog.Get(itemId) == null) return false;
            var already = Array.Find(current.EquippedItems, x => x != null && x.InstanceId == instanceId);
            if (already == null)
                already = Array.Find(current.EquippedItems, x => x != null &&
                    string.IsNullOrEmpty(x.InstanceId) && x.CreatureId == creatureId);
            if (already != null && already.ItemId == itemId && already.InstanceId == instanceId) return true;
            var otherOwner = Array.Find(current.EquippedItems, x => x != null && x.ItemId == itemId && x != already);
            if (otherOwner != null || GetInventoryQuantity(itemId) <= 0) return false;

            string previous = JsonUtility.ToJson(current);
            if (already != null) ChangeInventoryQuantity(already.ItemId, 1);
            ChangeInventoryQuantity(itemId, -1);
            if (already == null)
            {
                var list = new System.Collections.Generic.List<EquippedItemData>(current.EquippedItems);
                list.Add(new EquippedItemData { CreatureId = creatureId, InstanceId = instanceId, ItemId = itemId });
                current.EquippedItems = list.ToArray();
            }
            else
            {
                already.CreatureId = creatureId;
                already.InstanceId = instanceId;
                already.ItemId = itemId;
            }
            if (Save()) return true;
            current = JsonUtility.FromJson<CampaignSaveData>(previous) ?? new CampaignSaveData();
            return false;
        }

        public static bool UnequipEquipmentForInstance(string instanceId)
        {
            EnsureLoaded();
            if (string.IsNullOrEmpty(instanceId)) return false;
            var equipped = Array.Find(current.EquippedItems, x => x != null && x.InstanceId == instanceId);
            if (equipped == null) return false;
            string previous = JsonUtility.ToJson(current);
            ChangeInventoryQuantity(equipped.ItemId, 1);
            current.EquippedItems = Array.FindAll(current.EquippedItems, x => x != equipped);
            if (Save()) return true;
            current = JsonUtility.FromJson<CampaignSaveData>(previous) ?? new CampaignSaveData();
            return false;
        }

        public static bool MigrateLegacyEquipmentToInstances(string[] creatureIds, string[] instanceIds)
        {
            EnsureLoaded();
            if (creatureIds == null || instanceIds == null || creatureIds.Length != instanceIds.Length) return false;
            var firstInstanceByCreature = new System.Collections.Generic.Dictionary<string, string>(StringComparer.Ordinal);
            for (int i = 0; i < creatureIds.Length; i++)
                if (!string.IsNullOrEmpty(creatureIds[i]) && !string.IsNullOrEmpty(instanceIds[i]) &&
                    !firstInstanceByCreature.ContainsKey(creatureIds[i]))
                    firstInstanceByCreature.Add(creatureIds[i], instanceIds[i]);

            string previous = JsonUtility.ToJson(current);
            bool changed = false;
            foreach (var entry in current.EquippedItems ?? Array.Empty<EquippedItemData>())
            {
                if (entry == null || !string.IsNullOrEmpty(entry.InstanceId) || string.IsNullOrEmpty(entry.CreatureId)) continue;
                if (!firstInstanceByCreature.TryGetValue(entry.CreatureId, out string instanceId)) continue;
                entry.InstanceId = instanceId;
                changed = true;
            }
            if (!changed) return true;
            if (Save()) return true;
            current = JsonUtility.FromJson<CampaignSaveData>(previous) ?? new CampaignSaveData();
            return false;
        }

"""

campaign = replace_once(campaign, "        private static int SaturatingAdd(int currentValue, int increment)", collection_api + "        private static int SaturatingAdd(int currentValue, int increment)", "collection API")

# Keep the old starter-roster equipment API isolated from instance-bound summon equipment.
campaign = replace_once(campaign,
    "var alreadyEquipped = Array.Find(current.EquippedItems, x => x != null && x.CreatureId == creatureId);",
    "var alreadyEquipped = Array.Find(current.EquippedItems, x => x != null && string.IsNullOrEmpty(x.InstanceId) && x.CreatureId == creatureId);",
    "legacy equipment owner lookup")
campaign = replace_once(campaign,
    "var otherOwner = Array.Find(current.EquippedItems, x => x != null && x.CreatureId != creatureId && x.ItemId == itemId);",
    "var otherOwner = Array.Find(current.EquippedItems, x => x != null && x.ItemId == itemId && x != alreadyEquipped);",
    "legacy equipment unique item guard")
campaign = replace_once(campaign,
    "var entry = Array.Find(current.EquippedItems, x => x != null && x.CreatureId == creatureId);",
    "var entry = Array.Find(current.EquippedItems, x => x != null && string.IsNullOrEmpty(x.InstanceId) && x.CreatureId == creatureId);",
    "legacy equipment lookup")

# Keep dynamically catalogued GLK-* creatures when normalizing campaign save data.
campaign = replace_once(campaign,
    '            string[] roster = { "IGNIS", "SHIP", "BRUM", "FROST", "VOLT" };\n            var validCreatures = new System.Collections.Generic.HashSet<string>(roster);',
    "",
    "remove starter-only creature whitelist")
creature_whitelist_check = "!validCreatures.Contains(entry.CreatureId)"
if campaign.count(creature_whitelist_check) != 3:
    raise SystemExit("CampaignProgress creature normalization checks changed; expected exactly three whitelist checks")
campaign = campaign.replace(creature_whitelist_check, "!IsKnownCreature(entry.CreatureId)")
if creature_whitelist_check in campaign:
    raise SystemExit("CampaignProgress still contains starter-only creature filtering")

campaign = replace_once(campaign,
    "            var usedCreatures = new System.Collections.Generic.HashSet<string>();",
    "            var usedOwners = new System.Collections.Generic.HashSet<string>();",
    "equipment owner uniqueness set")
campaign = replace_once(campaign,
    "            foreach (var entry in data.EquippedItems ?? Array.Empty<EquippedItemData>())\n            {",
    "            foreach (var entry in data.EquippedItems ?? Array.Empty<EquippedItemData>())\n            {\n                string ownerKey = string.IsNullOrEmpty(entry == null ? null : entry.InstanceId) ? \"CREATURE:\" + (entry == null ? string.Empty : entry.CreatureId) : \"INSTANCE:\" + entry.InstanceId;",
    "equipment owner key")
campaign = replace_once(campaign,
    "usedCreatures.Contains(entry.CreatureId) || usedItems.Contains(entry.ItemId)",
    "usedOwners.Contains(ownerKey) || usedItems.Contains(entry.ItemId)",
    "equipment owner uniqueness check")
campaign = replace_once(campaign,
    "                usedCreatures.Add(entry.CreatureId);",
    "                usedOwners.Add(ownerKey);",
    "record equipment owner")

# Refuse to overwrite an unreadable campaign save with a fresh empty state.
campaign = replace_once(campaign,
    "        private static CampaignSaveData current;",
    "        private static CampaignSaveData current;\n        private static bool saveBlocked;",
    "campaign save recovery guard state")
campaign = replace_once(campaign,
    "            EnsureLoaded();\n            try\n            {\n                string path = GetSavePath();",
    "            EnsureLoaded();\n            if (saveBlocked) { Debug.LogError(\"GLIKA campaign save is unreadable; writes are blocked to protect existing data.\"); return false; }\n            try\n            {\n                string path = GetSavePath();",
    "block campaign writes after failed recovery")
campaign = replace_once(campaign,
    "            if (loaded == null) return;",
    "            if (loaded == null)\n            {\n                if (File.Exists(path) || File.Exists(backupPath))\n                {\n                    saveBlocked = true;\n                    Debug.LogError(\"GLIKA campaign save and backup are unreadable or unsupported. Existing files were preserved; no empty save will be written.\");\n                }\n                return;\n            }",
    "detect unrecoverable campaign save")
campaign = replace_once(campaign,
    "                var loaded = JsonUtility.FromJson<CampaignSaveData>(File.ReadAllText(path));",
    "                string json = File.ReadAllText(path);\n                string trimmed = json == null ? string.Empty : json.Trim();\n                if (string.IsNullOrEmpty(trimmed) || !trimmed.StartsWith(\"{\", StringComparison.Ordinal) || !trimmed.EndsWith(\"}\", StringComparison.Ordinal) || !trimmed.Contains(\"SaveVersion\")) return null;\n                var loaded = JsonUtility.FromJson<CampaignSaveData>(trimmed);",
    "strict campaign save validation")
campaign_path.write_text(campaign, encoding="utf-8")

target = RUNTIME_DIR / "SummonService.cs"
target.write_text(source, encoding="utf-8")


# Persistent collection, duplicate rewards, filters and squad selection.
collection_source = r'''using System;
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
    }

    [Serializable]
    internal sealed class CollectionSaveData
    {
        public int SaveVersion = 1;
        public int Shards;
        public bool StarterRewardClaimed;
        public CollectionCreatureInstance[] Creatures = Array.Empty<CollectionCreatureInstance>();
        public string[] ClaimedRewardIds = Array.Empty<string>();
        public string[] SquadSlots = Array.Empty<string>();
    }

    public enum CollectionSort
    {
        AcquiredNewest, AcquiredOldest, Name, Rarity, Copies
    }

    public static class CollectionRosterService
    {
        public const int SquadCapacity = 5;
        private const string SaveName = "glika_collection_roster.json";
        private static CollectionSaveData data;

        public static bool StarterRewardClaimed { get { EnsureLoaded(); return data.StarterRewardClaimed; } }
        public static int Shards { get { EnsureLoaded(); return data.Shards; } }
        public static int Count { get { EnsureLoaded(); return data.Creatures.Length; } }

        public static CollectionCreatureInstance[] GetAll()
        {
            EnsureLoaded();
            return data.Creatures.Select(Clone).ToArray();
        }

        public static CollectionCreatureInstance[] GetFiltered(string rarity, string className,
            bool favoritesOnly, CollectionSort sort)
        {
            EnsureLoaded();
            IEnumerable<CollectionCreatureInstance> query = data.Creatures;
            if (!string.IsNullOrEmpty(rarity))
                query = query.Where(x => string.Equals(x.Rarity, rarity, StringComparison.OrdinalIgnoreCase));
            if (!string.IsNullOrEmpty(className))
                query = query.Where(x => string.Equals(SummonService.GetCreatureClass(x.CreatureId), className, StringComparison.OrdinalIgnoreCase));
            if (favoritesOnly) query = query.Where(x => x.IsFavorite);
            // Class filtering is resolved against the summon catalog by the presentation layer.
            switch (sort)
            {
                case CollectionSort.AcquiredOldest: query = query.OrderBy(x => x.AcquiredUtcTicks); break;
                case CollectionSort.Rarity: query = query.OrderByDescending(x => RarityRank(x.Rarity)); break;
                case CollectionSort.Copies:
                    query = query.OrderByDescending(x => data.Creatures.Count(y => y.CreatureId == x.CreatureId)); break;
                default: query = query.OrderByDescending(x => x.AcquiredUtcTicks); break;
            }
            return query.Select(Clone).ToArray();
        }

        public static int GetCopyCount(string creatureId)
        {
            EnsureLoaded();
            return data.Creatures.Count(x => x.CreatureId == creatureId);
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
                IsNew = true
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
            return data.SquadSlots.Count(x => !string.IsNullOrEmpty(x)) > 0 &&
                data.SquadSlots.Where(x => !string.IsNullOrEmpty(x)).Distinct().Count() ==
                data.SquadSlots.Count(x => !string.IsNullOrEmpty(x));
        }

        private static void EnsureLoaded()
        {
            if (data != null) return;
            data = new CollectionSaveData();
            string path = SavePath();
            CollectionSaveData loaded = Read(path) ?? Read(path + ".bak");
            if (loaded == null || loaded.SaveVersion != 1) { EnsureSquadSize(); return; }
            data = loaded;
            if (data.Creatures == null) data.Creatures = Array.Empty<CollectionCreatureInstance>();
            if (data.ClaimedRewardIds == null) data.ClaimedRewardIds = Array.Empty<string>();
            data.Shards = Math.Max(0, data.Shards);
            var seenInstances = new HashSet<string>();
            data.Creatures = data.Creatures.Where(x => x != null &&
                !string.IsNullOrEmpty(x.InstanceId) && !string.IsNullOrEmpty(x.CreatureId) &&
                IsValidRarity(x.Rarity) && seenInstances.Add(x.InstanceId)).ToArray();
            data.ClaimedRewardIds = data.ClaimedRewardIds.Where(x => !string.IsNullOrEmpty(x)).Distinct().ToArray();
            EnsureSquadSize();
            var used = new HashSet<string>();
            for (int i = 0; i < data.SquadSlots.Length; i++)
                if (!string.IsNullOrEmpty(data.SquadSlots[i]) &&
                    (!data.Creatures.Any(x => x.InstanceId == data.SquadSlots[i]) || !used.Add(data.SquadSlots[i])))
                    data.SquadSlots[i] = string.Empty;
        }

        private static CollectionSaveData Read(string path)
        {
            try { return File.Exists(path) ? JsonUtility.FromJson<CollectionSaveData>(File.ReadAllText(path)) : null; }
            catch (Exception e) { Debug.LogWarning("GLIKA collection save read failed: " + e.Message); return null; }
        }

        private static string SavePath() { return Path.Combine(Application.persistentDataPath, SaveName); }

        private static bool Save()
        {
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
                Rarity=x.Rarity, AcquiredUtcTicks=x.AcquiredUtcTicks, IsFavorite=x.IsFavorite, IsNew=x.IsNew };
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
'''
collection_target = RUNTIME_DIR / "CollectionRosterService.cs"
collection_target.write_text(collection_source, encoding="utf-8")

# Three focused implementation folders: collection data, squad rules, and the collection UI.
collection_module = PATCH_DIR / "Collection" / "CollectionRosterService.cs"
squad_module = PATCH_DIR / "Squad" / "SquadRosterService.cs"
ui_module = PATCH_DIR / "UI" / "CollectionRosterPanel.cs"
for module in (collection_module, squad_module, ui_module):
    if not module.is_file():
        raise SystemExit("Missing collection/squad module: " + str(module))
shutil.copyfile(collection_module, RUNTIME_DIR / "CollectionRosterService.cs")
shutil.copyfile(squad_module, RUNTIME_DIR / "SquadRosterService.cs")
shutil.copyfile(ui_module, RUNTIME_DIR / "CollectionRosterPanel.cs")

# Focused EditMode tests are copied only into the disposable Unity project.
editmode_source = PATCH_DIR / "Tests" / "EditMode"
editmode_target = PROJECT / "Assets" / "Tests" / "EditMode"
for test_name in ("GLIKA.Summoners.EditModeTests.asmdef", "EquipmentInstancePersistenceTests.cs"):
    source_file = editmode_source / test_name
    if not source_file.is_file():
        raise SystemExit("Missing equipment EditMode test source: " + str(source_file))
    editmode_target.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source_file, editmode_target / test_name)


# Align generated legacy starter SkillDefinition assets with the live battle contract.
# This edits only the disposable Unity copy at PROJECT, never the protected source tree.
factory_path = PROJECT / "Assets" / "Editor" / "GlikaSummonersAssetFactory.cs"
if not factory_path.is_file():
    raise SystemExit("Missing starter ScriptableObject factory: " + str(factory_path))
factory_text = factory_path.read_text(encoding="utf-8")
factory_replacements = (
    ("SkillEffect.ApplyBurn, 48, 3, 2", "SkillEffect.ApplyBurn, 48, 3, 3"),
    ("SkillEffect.HealLowestAlly, 35, 3, 0", "SkillEffect.HealLowestAlly, 40, 3, 0"),
    ("SkillEffect.GrantShield, 45, 3, 0", "SkillEffect.GrantShield, 55, 3, 0"),
)
for old_value, new_value in factory_replacements:
    if old_value in factory_text:
        factory_text = factory_text.replace(old_value, new_value, 1)
    elif new_value in factory_text:
        # The protected source factory may already contain the corrected values.
        continue
    else:
        raise SystemExit("Starter skill asset patch point missing: " + old_value)
factory_path.write_text(factory_text, encoding="utf-8")

print("Generated summon, persistent collection and squad runtime services.")
