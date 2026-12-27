#if UNITY_EDITOR
using System;
using UnityEditor;
using UnityEngine;

namespace Glika.Summoners.Editor
{
    public static class GlikaSummonersAssetFactory
    {
        private const string Root = "Assets/Resources/GLIKA";

        [MenuItem("GLIKA/Summoners/Create Starter Roster")]
        public static void CreateStarterRoster()
        {
            EnsureStarterRosterAssets();
            EditorUtility.DisplayDialog("GLIKA: SUMMONERS", "Starter creature and skill assets are ready in Resources.", "OK");
        }

        public static void EnsureStarterRosterAssets()
        {
            EnsureFolder("Creatures");
            EnsureFolder("Skills");

            CreateSkill("Skill_IGNIS_Flame", "Flame Burst", "Deals heavy fire damage and burns the target.", SkillEffect.ApplyBurn, 48, 3, 3, 10);
            CreateSkill("Skill_SHIP_Renewal", "Verdant Renewal", "Restores health to the most wounded ally.", SkillEffect.HealLowestAlly, 40, 3, 0);
            CreateSkill("Skill_BRUM_Aegis", "Stone Aegis", "Grants a strong protective shield.", SkillEffect.GrantShield, 55, 3, 0);
            CreateSkill("Skill_FROST_AbsoluteZero", "Absolute Zero", "Deals ice damage and freezes the target.", SkillEffect.Freeze, 38, 3, 1);
            CreateSkill("Skill_VOLT_Overload", "Overload", "Deals electric damage, stuns the target and chains to another enemy.", SkillEffect.Stun, 42, 3, 1, 0, true, 0.5f);

            CreateCreature("IGNIS", CreatureElement.Fire, CreatureRole.Attacker, 125, 24, 13, 18, new Color(1f, .30f, .12f), "Skill_IGNIS_Flame", "A fierce fire guardian who turns pressure into overwhelming attacks.");
            CreateCreature("SHIP", CreatureElement.Nature, CreatureRole.Support, 145, 13, 17, 15, new Color(.25f, .82f, .38f), "Skill_SHIP_Renewal", "A calm nature guardian who restores the strength of allies.");
            CreateCreature("BRUM", CreatureElement.Earth, CreatureRole.Defender, 175, 17, 23, 8, new Color(.66f, .48f, .28f), "Skill_BRUM_Aegis", "An unshakable earth guardian who protects the team.");
            CreateCreature("FROST", CreatureElement.Ice, CreatureRole.Control, 120, 19, 12, 17, new Color(.32f, .78f, 1f), "Skill_FROST_AbsoluteZero", "An ice guardian who controls the rhythm of battle.");
            CreateCreature("VOLT", CreatureElement.Electric, CreatureRole.Speed, 112, 21, 11, 23, new Color(1f, .86f, .22f), "Skill_VOLT_Overload", "A swift electric guardian who disrupts enemy turns.");

            AssetDatabase.SaveAssets();
            AssetDatabase.Refresh();
            ValidateStarterRosterAssets();
        }

        private static void ValidateStarterRosterAssets()
        {
            string[] ids = { "IGNIS", "SHIP", "BRUM", "FROST", "VOLT" };
            foreach (string id in ids)
            {
                var creature = AssetDatabase.LoadAssetAtPath<CreatureDefinition>(Root + "/Creatures/Creature_" + id + ".asset");
                if (creature == null || creature.SignatureSkill == null)
                    throw new InvalidOperationException("Starter fighter or signature skill asset is missing: " + id);
                if (string.IsNullOrEmpty(creature.CreatureId) || creature.MaxHealth <= 0 ||
                    creature.Attack < 0 || creature.Defense < 0 || creature.Speed < 0)
                    throw new InvalidOperationException("Starter fighter data is invalid: " + id);

                SkillDefinition skill = creature.SignatureSkill;
                if (id == "IGNIS" && (skill.Effect != SkillEffect.ApplyBurn || skill.Power != 48 || skill.Duration != 3 || skill.SecondaryPower != 10))
                    throw new InvalidOperationException("IGNIS burn configuration is invalid.");
                if (id == "SHIP" && (skill.Effect != SkillEffect.HealLowestAlly || skill.Power != 40))
                    throw new InvalidOperationException("SHIP healing configuration is invalid.");
                if (id == "BRUM" && (skill.Effect != SkillEffect.GrantShield || skill.Power != 55))
                    throw new InvalidOperationException("BRUM shield configuration is invalid.");
                if (id == "FROST" && (skill.Effect != SkillEffect.Freeze || skill.Power != 38 || skill.Duration != 1))
                    throw new InvalidOperationException("FROST control configuration is invalid.");
                if (id == "VOLT" && (skill.Effect != SkillEffect.Stun || skill.Power != 42 ||
                    skill.Duration != 1 || !skill.ChainToNextEnemy || Mathf.Abs(skill.ChainDamageRatio - 0.5f) > 0.001f))
                    throw new InvalidOperationException("VOLT chain configuration is invalid.");
            }
        }

        private static void EnsureFolder(string name)
        {
            if (!AssetDatabase.IsValidFolder("Assets/Resources"))
                AssetDatabase.CreateFolder("Assets", "Resources");
            if (!AssetDatabase.IsValidFolder("Assets/Resources/GLIKA"))
                AssetDatabase.CreateFolder("Assets/Resources", "GLIKA");

            string path = Root + "/" + name;
            if (!AssetDatabase.IsValidFolder(path))
                AssetDatabase.CreateFolder(Root, name);
        }

        private static void CreateSkill(string file, string title, string description, SkillEffect effect, int power, int cooldown, int duration, int secondaryPower = 0, bool chainToNextEnemy = false, float chainDamageRatio = 0.5f)
        {
            string path = Root + "/Skills/" + file + ".asset";
            var asset = AssetDatabase.LoadAssetAtPath<SkillDefinition>(path);
            if (asset == null) asset = ScriptableObject.CreateInstance<SkillDefinition>();
            Set(asset, "displayName", title);
            Set(asset, "description", description);
            Set(asset, "effect", effect);
            Set(asset, "power", power);
            Set(asset, "cooldown", cooldown);
            Set(asset, "duration", duration);
            Set(asset, "secondaryPower", secondaryPower);
            Set(asset, "chainToNextEnemy", chainToNextEnemy);
            Set(asset, "chainDamageRatio", chainDamageRatio);
            if (AssetDatabase.LoadAssetAtPath<SkillDefinition>(path) == null)
                AssetDatabase.CreateAsset(asset, path);
            else
                EditorUtility.SetDirty(asset);
        }

        private static void CreateCreature(string id, CreatureElement element, CreatureRole role, int hp, int attack, int defense, int speed, Color color, string skillName, string lore)
        {
            string path = Root + "/Creatures/Creature_" + id + ".asset";
            var asset = AssetDatabase.LoadAssetAtPath<CreatureDefinition>(path);
            if (asset == null) asset = ScriptableObject.CreateInstance<CreatureDefinition>();
            Set(asset, "creatureId", id);
            Set(asset, "displayName", id);
            Set(asset, "element", element);
            Set(asset, "role", role);
            Set(asset, "maxHealth", hp);
            Set(asset, "attack", attack);
            Set(asset, "defense", defense);
            Set(asset, "speed", speed);
            Set(asset, "accentColor", color);
            Set(asset, "lore", lore);
            var skill = AssetDatabase.LoadAssetAtPath<SkillDefinition>(Root + "/Skills/" + skillName + ".asset");
            Set(asset, "signatureSkill", skill);
            if (AssetDatabase.LoadAssetAtPath<CreatureDefinition>(path) == null)
                AssetDatabase.CreateAsset(asset, path);
            else
                EditorUtility.SetDirty(asset);
        }

        private static void Set<T>(UnityEngine.Object target, string property, T value)
        {
            var serialized = new SerializedObject(target);
            serialized.FindProperty(property).SetValue(value);
            serialized.ApplyModifiedPropertiesWithoutUndo();
        }
    }

    internal static class SerializedPropertyExtensions
    {
        public static void SetValue<T>(this SerializedProperty property, T value)
        {
            if (typeof(T) == typeof(string)) property.stringValue = value as string;
            else if (typeof(T) == typeof(int)) property.intValue = (int)(object)value;
            else if (typeof(T) == typeof(float)) property.floatValue = (float)(object)value;
            else if (typeof(T) == typeof(bool)) property.boolValue = (bool)(object)value;
            else if (typeof(T) == typeof(Color)) property.colorValue = (Color)(object)value;
            else if (typeof(T).IsEnum) property.enumValueIndex = Convert.ToInt32(value);
            else if (typeof(UnityEngine.Object).IsAssignableFrom(typeof(T))) property.objectReferenceValue = value as UnityEngine.Object;
        }
    }
}
#endif
