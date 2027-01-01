using System;
using UnityEngine;

namespace Glika.Summoners
{
    public enum AbilityKind { Active, Passive }
    public enum AbilityTargetRule
    {
        Self, EnemySingle, EnemyAll, AllySingle, AllyLowestHpRatio,
        AllyAll, SelfOrAlly, AllAllies, AllEnemies, AnySingle
    }
    public enum AbilityEffect
    {
        Damage, Heal, Shield, BuffAttack, DebuffAttack,
        ApplyBurn, Freeze, Stun, Cleanse, Summon
    }
    public enum PassiveTrigger
    {
        BattleStart, TurnStart, BeforeAttack, AfterAttack, BeforeDamage,
        AfterDamage, AfterHeal, AllyDeath, EnemyDeath, TurnEnd
    }
    public enum AbilityResource { None, Mana, Energy }

    [Serializable]
    public sealed class AbilityDefinition
    {
        [SerializeField] private string id;
        [SerializeField] private string displayName;
        [SerializeField, TextArea] private string description;
        [SerializeField] private AbilityKind kind = AbilityKind.Active;
        [SerializeField] private AbilityEffect effect = AbilityEffect.Damage;
        [SerializeField] private AbilityTargetRule targetRule = AbilityTargetRule.EnemySingle;
        [SerializeField] private AbilityResource resource = AbilityResource.None;
        [SerializeField, Min(0)] private int resourceCost;
        [SerializeField, Min(0)] private int cooldownTurns = 1;
        [SerializeField, Min(0)] private int durationTurns;
        [SerializeField, Min(0f)] private float power = 1f;
        [SerializeField, Min(0f)] private float secondaryPower;
        [SerializeField, Min(1)] private int maxTargets = 1;
        [SerializeField] private bool chainToNextTarget;
        [SerializeField, Range(0f, 1f)] private float chainPowerRatio = .5f;

        public string Id => id;
        public string DisplayName => displayName;
        public string Description => description;
        public AbilityKind Kind => kind;
        public AbilityEffect Effect => effect;
        public AbilityTargetRule TargetRule => targetRule;
        public AbilityResource Resource => resource;
        public int ResourceCost => resourceCost;
        public int CooldownTurns => cooldownTurns;
        public int DurationTurns => durationTurns;
        public float Power => power;
        public float SecondaryPower => secondaryPower;
        public int MaxTargets => maxTargets;
        public bool ChainToNextTarget => chainToNextTarget;
        public float ChainPowerRatio => chainPowerRatio;

        public static AbilityDefinition FromLegacySignatureSkill(string legacyId, string legacyName,
            string legacyEffect, float legacyPower, int legacyCooldown, string legacyTargetRule,
            int legacyDuration, int legacySecondaryPower, bool legacyChain, float legacyChainRatio)
        {
            var result = new AbilityDefinition
            {
                id = legacyId,
                displayName = legacyName,
                kind = AbilityKind.Active,
                power = legacyPower,
                cooldownTurns = legacyCooldown,
                durationTurns = legacyDuration,
                secondaryPower = legacySecondaryPower,
                chainToNextTarget = legacyChain,
                chainPowerRatio = legacyChainRatio,
                resource = AbilityResource.None,
                resourceCost = 0,
                maxTargets = legacyChain ? 2 : 1
            };
            switch ((legacyEffect ?? string.Empty).Trim())
            {
                case "Damage": result.effect = AbilityEffect.Damage; break;
                case "Heal": result.effect = AbilityEffect.Heal; break;
                case "Shield": result.effect = AbilityEffect.Shield; break;
                case "Buff": result.effect = AbilityEffect.BuffAttack; break;
                case "ApplyBurn": result.effect = AbilityEffect.ApplyBurn; break;
                case "Freeze": result.effect = AbilityEffect.Freeze; break;
                case "Stun": result.effect = AbilityEffect.Stun; break;
                case "Cleanse": result.effect = AbilityEffect.Cleanse; break;
                default: result.id = string.Empty; break;
            }
            switch ((legacyTargetRule ?? string.Empty).Trim())
            {
                case "EnemySingle": result.targetRule = AbilityTargetRule.EnemySingle; break;
                case "AllyLowestHpRatio": result.targetRule = AbilityTargetRule.AllyLowestHpRatio; break;
                case "SelfOrAlly": result.targetRule = AbilityTargetRule.SelfOrAlly; break;
                default: result.id = string.Empty; break;
            }
            return result;
        }

        public bool IsValid(out string error)
        {
            if (string.IsNullOrWhiteSpace(id)) { error = "Ability ID is empty."; return false; }
            if (string.IsNullOrWhiteSpace(displayName)) { error = id + ": display name is empty."; return false; }
            if (resourceCost < 0 || cooldownTurns < 0 || durationTurns < 0 || power < 0f || secondaryPower < 0f)
            { error = id + ": negative numeric value."; return false; }
            if (float.IsNaN(power) || float.IsInfinity(power) || float.IsNaN(secondaryPower) || float.IsInfinity(secondaryPower))
            { error = id + ": non-finite power."; return false; }
            if (maxTargets < 1) { error = id + ": maxTargets must be positive."; return false; }
            if (float.IsNaN(chainPowerRatio) || float.IsInfinity(chainPowerRatio) ||
                chainPowerRatio < 0f || chainPowerRatio > 1f)
            { error = id + ": chainPowerRatio must be between 0 and 1."; return false; }
            if (chainToNextTarget && (effect != AbilityEffect.Damage || chainPowerRatio <= 0f))
            { error = id + ": chaining requires Damage and a positive ratio."; return false; }
            if (resource == AbilityResource.None && resourceCost != 0)
            { error = id + ": resource cost must be zero when resource is None."; return false; }
            if ((effect == AbilityEffect.ApplyBurn || effect == AbilityEffect.Freeze || effect == AbilityEffect.Stun ||
                 effect == AbilityEffect.BuffAttack || effect == AbilityEffect.DebuffAttack) && durationTurns < 1)
            { error = id + ": this effect requires durationTurns >= 1."; return false; }
            if (effect == AbilityEffect.ApplyBurn && secondaryPower <= 0f)
            { error = id + ": ApplyBurn requires secondaryPower > 0."; return false; }
            error = null;
            return true;
        }
    }

    [Serializable]
    public sealed class PassiveDefinition
    {
        [SerializeField] private string id;
        [SerializeField] private string displayName;
        [SerializeField, TextArea] private string description;
        [SerializeField] private PassiveTrigger trigger;
        [SerializeField] private AbilityEffect effect;
        [SerializeField] private AbilityTargetRule targetRule = AbilityTargetRule.Self;
        [SerializeField, Min(0f)] private float power = 1f;
        [SerializeField, Min(0)] private int durationTurns;
        [SerializeField, Min(0)] private int internalCooldownTurns;
        [SerializeField, Range(0f, 1f)] private float chance = 1f;
        [SerializeField, Min(0)] private int maxActivationsPerBattle;

        public string Id => id;
        public string DisplayName => displayName;
        public string Description => description;
        public PassiveTrigger Trigger => trigger;
        public AbilityEffect Effect => effect;
        public AbilityTargetRule TargetRule => targetRule;
        public float Power => power;
        public int DurationTurns => durationTurns;
        public int InternalCooldownTurns => internalCooldownTurns;
        public float Chance => chance;
        public int MaxActivationsPerBattle => maxActivationsPerBattle;

        public static bool TryCreateFromCatalog(string id, string displayName, string description,
            string triggerName, string effectName, string targetRuleName, float power,
            int durationTurns, int internalCooldownTurns, float chance, int maxActivationsPerBattle,
            out PassiveDefinition definition, out string error)
        {
            definition = null;
            error = null;
            if (!Enum.TryParse<PassiveTrigger>(triggerName, true, out PassiveTrigger parsedTrigger) ||
                !Enum.IsDefined(typeof(PassiveTrigger), parsedTrigger))
            { error = (id ?? "<passive>") + ": unsupported trigger " + triggerName + "."; return false; }
            if (!Enum.TryParse<AbilityEffect>(effectName, true, out AbilityEffect parsedEffect) ||
                !Enum.IsDefined(typeof(AbilityEffect), parsedEffect))
            { error = (id ?? "<passive>") + ": unsupported effect " + effectName + "."; return false; }
            if (!Enum.TryParse<AbilityTargetRule>(targetRuleName, true, out AbilityTargetRule parsedTarget) ||
                !Enum.IsDefined(typeof(AbilityTargetRule), parsedTarget))
            { error = (id ?? "<passive>") + ": unsupported target rule " + targetRuleName + "."; return false; }

            bool offensive = parsedEffect == AbilityEffect.Damage || parsedEffect == AbilityEffect.ApplyBurn ||
                parsedEffect == AbilityEffect.Freeze || parsedEffect == AbilityEffect.Stun;
            bool allyEffect = parsedEffect == AbilityEffect.Heal || parsedEffect == AbilityEffect.Shield ||
                parsedEffect == AbilityEffect.BuffAttack || parsedEffect == AbilityEffect.Cleanse;
            if (!offensive && !allyEffect)
            { error = id + ": passive effect is not implemented by the battle adapter: " + parsedEffect + "."; return false; }
            if (offensive && parsedTarget != AbilityTargetRule.EnemySingle)
            { error = id + ": offensive passives currently require EnemySingle."; return false; }
            if (allyEffect && parsedTarget != AbilityTargetRule.Self &&
                parsedTarget != AbilityTargetRule.AllySingle &&
                parsedTarget != AbilityTargetRule.AllyLowestHpRatio &&
                parsedTarget != AbilityTargetRule.SelfOrAlly)
            { error = id + ": support passives currently require Self, AllySingle, AllyLowestHpRatio or SelfOrAlly."; return false; }

            var result = new PassiveDefinition
            {
                id = id, displayName = displayName, description = description,
                trigger = parsedTrigger, effect = parsedEffect, targetRule = parsedTarget,
                power = power, durationTurns = durationTurns,
                internalCooldownTurns = internalCooldownTurns, chance = chance,
                maxActivationsPerBattle = maxActivationsPerBattle
            };
            if (!result.IsValid(out error)) return false;
            definition = result;
            return true;
        }

        public bool IsValid(out string error)
        {
            if (string.IsNullOrWhiteSpace(id) || string.IsNullOrWhiteSpace(displayName))
            { error = "Passive ID and display name are required."; return false; }
            if (float.IsNaN(power) || float.IsInfinity(power) || power < 0f ||
                float.IsNaN(chance) || float.IsInfinity(chance) || chance < 0f || chance > 1f ||
                durationTurns < 0 || internalCooldownTurns < 0 || maxActivationsPerBattle < 0)
            { error = id + ": invalid passive numeric values."; return false; }
            if ((effect == AbilityEffect.BuffAttack || effect == AbilityEffect.DebuffAttack ||
                 effect == AbilityEffect.ApplyBurn || effect == AbilityEffect.Freeze || effect == AbilityEffect.Stun) &&
                durationTurns < 1)
            { error = id + ": timed passive effect requires durationTurns >= 1."; return false; }
            error = null;
            return true;
        }
    }
}
