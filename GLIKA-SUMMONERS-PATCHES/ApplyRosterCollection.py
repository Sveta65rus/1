#!/usr/bin/env python3
"""Build the 25-fighter GLIKA catalog in the disposable Unity copy only."""
from pathlib import Path

root = Path("GLIKA-SUMMONERS-UNITY/Assets")
definition = root / "_Project/Scripts/Creatures/CreatureDefinition.cs"
text = definition.read_text(encoding="utf-8")
if "public enum CreatureFaction" not in text:
    text = text.replace(
        "    public enum CreatureRole { Attacker, Support, Defender, Control, Speed }\n",
        "    public enum CreatureRole { Attacker, Support, Defender, Control, Speed }\n"
        "    public enum CreatureFaction { Matrix, Wild, Ancient, Abyss, Celestial }\n"
        "    public enum CreatureRarity { Common, Uncommon, Rare, Epic, Legendary }\n")
    text = text.replace(
        "        [SerializeField] private CreatureRole role;\n",
        "        [SerializeField] private CreatureRole role;\n"
        "        [SerializeField] private CreatureFaction faction;\n"
        "        [SerializeField] private CreatureRarity rarity;\n")
    text = text.replace(
        "        public CreatureRole Role => role;\n",
        "        public CreatureRole Role => role;\n"
        "        public CreatureFaction Faction => faction;\n"
        "        public CreatureRarity Rarity => rarity;\n")
    definition.write_text(text, encoding="utf-8")

factory = root / "Editor/GlikaSummonersAssetFactory.cs"
text = factory.read_text(encoding="utf-8")
if "EnsureExtendedRosterAssets" not in text:
    marker = "            AssetDatabase.SaveAssets();\n            AssetDatabase.Refresh();\n            ValidateStarterRosterAssets();"
    assert text.count(marker) == 1
    text = text.replace(marker,
        "            EnsureExtendedRosterAssets();\n" + marker, 1)
    insert = r'''
        // The original five starter fighters above are intentionally preserved.
        // These 20 authored entries expand the catalog to 25 unique combatants.
        private static void EnsureExtendedRosterAssets()
        {
            string[] ids = {
                "CINDER", "MOSS", "BASALT", "GLACIER", "SPARK",
                "EMBERFOX", "THORNWITCH", "IRONROOT", "FROSTHOUND", "SKYJACKAL",
                "ASHEN", "TIDEBORN", "GRANITE", "NIGHTBLOOM", "STORMWING",
                "SUNWARD", "VOIDMANTIS", "RUNEBEAR", "CRYSTALIS", "DUSKREAPER"
            };
            string[] lore = {
                "A relentless flame raider that burns through enemy defenses.",
                "A patient wild healer that restores wounded allies.",
                "An ancient stone sentinel built to absorb punishment.",
                "A cold tactician that slows the enemy advance.",
                "A swift storm hunter that disrupts enemy actions.",
                "A fox spirit that strikes twice before retreating.",
                "A thorn mage that weakens enemy attack power.",
                "A rootbound guardian that shields the weakest ally.",
                "A frost predator that freezes a chosen target.",
                "A sky hunter that attacks with blinding speed.",
                "A wandering ash knight that grows stronger after each strike.",
                "A tide spirit that heals and protects the team.",
                "A mountain colossus that stands firm against bosses.",
                "A night gardener that drains strength from enemies.",
                "A winged stormcaller that chains damage across foes.",
                "A radiant guardian that empowers allied attacks.",
                "An abyssal hunter that stuns the enemy frontline.",
                "An ancient rune keeper that grants a heavy shield.",
                "A crystal oracle that freezes threats in place.",
                "A dusk executioner that delivers devastating single-target damage."
            };
            CreatureElement[] elements = {
                CreatureElement.Fire, CreatureElement.Nature, CreatureElement.Earth, CreatureElement.Ice, CreatureElement.Electric,
                CreatureElement.Fire, CreatureElement.Nature, CreatureElement.Earth, CreatureElement.Ice, CreatureElement.Electric,
                CreatureElement.Fire, CreatureElement.Nature, CreatureElement.Earth, CreatureElement.Ice, CreatureElement.Electric,
                CreatureElement.Fire, CreatureElement.Nature, CreatureElement.Earth, CreatureElement.Ice, CreatureElement.Electric
            };
            CreatureRole[] roles = {
                CreatureRole.Attacker, CreatureRole.Support, CreatureRole.Defender, CreatureRole.Control, CreatureRole.Speed,
                CreatureRole.Attacker, CreatureRole.Control, CreatureRole.Defender, CreatureRole.Attacker, CreatureRole.Speed,
                CreatureRole.Attacker, CreatureRole.Support, CreatureRole.Defender, CreatureRole.Control, CreatureRole.Speed,
                CreatureRole.Support, CreatureRole.Attacker, CreatureRole.Defender, CreatureRole.Control, CreatureRole.Attacker
            };
            CreatureFaction[] factions = {
                CreatureFaction.Wild, CreatureFaction.Wild, CreatureFaction.Ancient, CreatureFaction.Ancient, CreatureFaction.Matrix,
                CreatureFaction.Wild, CreatureFaction.Wild, CreatureFaction.Ancient, CreatureFaction.Ancient, CreatureFaction.Matrix,
                CreatureFaction.Abyss, CreatureFaction.Wild, CreatureFaction.Ancient, CreatureFaction.Abyss, CreatureFaction.Matrix,
                CreatureFaction.Celestial, CreatureFaction.Abyss, CreatureFaction.Ancient, CreatureFaction.Celestial, CreatureFaction.Abyss
            };
            CreatureRarity[] rarities = {
                CreatureRarity.Common, CreatureRarity.Common, CreatureRarity.Common, CreatureRarity.Common, CreatureRarity.Common,
                CreatureRarity.Uncommon, CreatureRarity.Uncommon, CreatureRarity.Uncommon, CreatureRarity.Uncommon, CreatureRarity.Uncommon,
                CreatureRarity.Rare, CreatureRarity.Rare, CreatureRarity.Rare, CreatureRarity.Rare, CreatureRarity.Rare,
                CreatureRarity.Epic, CreatureRarity.Epic, CreatureRarity.Epic, CreatureRarity.Epic, CreatureRarity.Legendary
            };
            SkillEffect[] effects = {
                SkillEffect.ApplyBurn, SkillEffect.HealLowestAlly, SkillEffect.GrantShield, SkillEffect.Freeze, SkillEffect.Stun,
                SkillEffect.Damage, SkillEffect.Buff, SkillEffect.GrantShield, SkillEffect.Freeze, SkillEffect.Damage,
                SkillEffect.ApplyBurn, SkillEffect.HealLowestAlly, SkillEffect.GrantShield, SkillEffect.Buff, SkillEffect.Stun,
                SkillEffect.Buff, SkillEffect.Stun, SkillEffect.GrantShield, SkillEffect.Freeze, SkillEffect.Damage
            };
            for (int i = 0; i < ids.Length; i++)
            {
                string id = ids[i];
                string skillFile = "Skill_" + id + "_Signature";
                int hp = 105 + (i % 5) * 13 + (int)rarities[i] * 5;
                int attack = 13 + (i * 7 % 14) + (int)rarities[i] * 2;
                int defense = 9 + (i * 5 % 13) + (int)rarities[i];
                int speed = 9 + (i * 3 % 15);
                int power = 28 + (i * 3 % 25) + (int)rarities[i] * 3;
                CreateSkill(skillFile, id + " Signature", lore[i], effects[i], power, 3,
                    effects[i] == SkillEffect.Freeze || effects[i] == SkillEffect.Stun || effects[i] == SkillEffect.ApplyBurn ? 1 : 0,
                    effects[i] == SkillEffect.ApplyBurn ? 6 : 0);
                Color color = Color.HSVToRGB((i * .137f) % 1f, .72f, 1f);
                CreateCreature(id, elements[i], roles[i], hp, attack, defense, speed, color, skillFile, lore[i]);
                string path = Root + "/Creatures/Creature_" + id + ".asset";
                var asset = AssetDatabase.LoadAssetAtPath<CreatureDefinition>(path);
                var serialized = new SerializedObject(asset);
                serialized.FindProperty("faction").enumValueIndex = (int)factions[i];
                serialized.FindProperty("rarity").enumValueIndex = (int)rarities[i];
                serialized.ApplyModifiedPropertiesWithoutUndo();
                EditorUtility.SetDirty(asset);
            }
        }

'''
    marker2 = "        private static void ValidateStarterRosterAssets()"
    assert text.count(marker2) == 1
    text = text.replace(marker2, insert + marker2, 1)
    factory.write_text(text, encoding="utf-8")

# Replace the current codex renderer with a catalog-driven collection view.
battle = root / "_Project/Scripts/Battle/BattlePrototype.cs"
text = battle.read_text(encoding="utf-8")
method_start = text.index("        private void RefreshCollection()")
method_end = text.index("        private void ToggleShop()", method_start)
method = r'''        private void RefreshCollection()
        {
            if (collectionText == null) return;
            var catalog = Resources.LoadAll<CreatureDefinition>("GLIKA/Creatures")
                .Where(x => x != null && !string.IsNullOrEmpty(x.CreatureId))
                .OrderBy(x => GlikaHeroes.Owned(x.CreatureId) ? 0 : 1)
                .ThenBy(x => x.Rarity).ThenBy(x => x.DisplayName, StringComparer.Ordinal)
                .ToArray();
            int opened = catalog.Count(x => GlikaHeroes.Owned(x.CreatureId));
            var lines = new List<string> {
                "GLIKA: КОЛЛЕКЦИЯ БОЙЦОВ",
                "ОТКРЫТО: " + opened + " / " + catalog.Length,
                "КЛАСС • ФРАКЦИЯ • СТИХИЯ • РЕДКОСТЬ", ""
            };
            foreach (var creature in catalog)
            {
                if (!GlikaHeroes.Owned(creature.CreatureId))
                {
                    lines.Add("🔒 ???  //  НЕ ОТКРЫТ");
                    lines.Add(creature.Rarity + " • " + creature.Role + " • " + creature.Faction + " • " + creature.Element);
                    lines.Add("");
                    continue;
                }
                int level = CampaignProgress.GetCreatureLevel(creature.CreatureId);
                int xp = CampaignProgress.GetCreatureExperience(creature.CreatureId);
                float growth = 1f + (level - 1) * 0.035f;
                var gear = CampaignProgress.GetEquippedEquipment(creature.CreatureId);
                int hp = Mathf.RoundToInt(creature.MaxHealth * growth) + (gear == null ? 0 : gear.Health);
                int attack = Mathf.RoundToInt(creature.Attack * growth) + (gear == null ? 0 : gear.Attack);
                int defense = Mathf.RoundToInt(creature.Defense * growth) + (gear == null ? 0 : gear.Defense);
                int speed = Mathf.Max(1, creature.Speed + (gear == null ? 0 : gear.Speed));
                int into = xp - CampaignProgress.GetExperienceForLevel(level);
                int next = CampaignProgress.GetExperienceForLevel(level + 1) - CampaignProgress.GetExperienceForLevel(level);
                lines.Add(creature.DisplayName + "  //  " + creature.Element + " • " + creature.Role +
                    " • " + creature.Faction + " • " + creature.Rarity);
                lines.Add("HP " + hp + "   ATK " + attack + "   DEF " + defense + "   SPD " + speed +
                    "   LV." + level + " XP " + into + "/" + next + "   ★" + GlikaHeroes.Stars(creature.CreatureId));
                lines.Add(creature.SignatureSkill == null ? "Умение: нет" :
                    "Умение: " + creature.SignatureSkill.DisplayName + " — " + creature.SignatureSkill.Description);
                lines.Add("");
            }
            lines.Add("ACHIEVEMENTS  //  MATRIX LEGACY");
            foreach (var achievement in AchievementCatalog.All)
                lines.Add((AchievementCatalog.IsUnlocked(achievement.Id) ? "[UNLOCKED] " : "[LOCKED] ") +
                          achievement.Title + " — " + achievement.Description);
            collectionText.text = string.Join("\n", lines);
        }

'''
text = text[:method_start] + method + text[method_end:]

# Make combat use the selected owned roster rather than a fixed five-person array.
start = text.index("            bool completeStarterDefinitions = PlayerRoster.All", text.index("private void BuildCombatants"))
end = text.index("\n            string[] enemyIds", start)
replacement = r'''            var ownedIds = GlikaHeroes.Ids.Where(id => GlikaHeroes.Owned(id) && byId.ContainsKey(id)).Take(5).ToArray();
            if (ownedIds.Length > 0)
            {
                for (int i = 0; i < ownedIds.Length; i++)
                {
                    var definition = byId[ownedIds[i]];
                    var spec = new CreatureSpec(
                        definition.DisplayName,
                        definition.Element.ToString().ToUpperInvariant(),
                        definition.MaxHealth,
                        definition.Attack,
                        definition.Defense,
                        definition.Speed,
                        definition.AccentColor,
                        definition,
                        definition.CreatureId);
                    allies.Add(CreateCombatant(spec, true, i));
                }
            }
            else
            {
                Debug.LogWarning("[GLIKA] No owned catalog fighters found. Using legacy starter roster as a safe fallback.");
                for (int i = 0; i < PlayerRoster.Length; i++)
                    allies.Add(CreateCombatant(PlayerRoster[i], true, i));
            }
'''
text = text[:start] + replacement + text[end:]
battle.write_text(text, encoding="utf-8")


# Expand the summon pool to match the authored 25-entry catalog.
menu = root / "_Project/Scripts/UI/GlikaMenu.cs"
text = menu.read_text(encoding="utf-8")
old_ids = 'public static readonly string[] Ids = { "IGNIS", "SHIP", "BRUM", "FROST", "VOLT" };'
new_ids = 'public static readonly string[] Ids = { "IGNIS", "SHIP", "BRUM", "FROST", "VOLT", "CINDER", "MOSS", "BASALT", "GLACIER", "SPARK", "EMBERFOX", "THORNWITCH", "IRONROOT", "FROSTHOUND", "SKYJACKAL", "ASHEN", "TIDEBORN", "GRANITE", "NIGHTBLOOM", "STORMWING", "SUNWARD", "VOIDMANTIS", "RUNEBEAR", "CRYSTALIS", "DUSKREAPER" };'
old_names = 'public static readonly string[] Names = { "ИГНИС", "ШИП", "БРУМ", "ФРОСТ", "ВОЛЬТ" };'
new_names = 'public static readonly string[] Names = { "ИГНИС", "ШИП", "БРУМ", "ФРОСТ", "ВОЛЬТ", "ПЕПЕЛ", "МОХ", "БАЗАЛЬТ", "ЛЕДНИК", "ИСКРА", "ПЕПЕЛЬНЫЙ ЛИС", "ТЕРНОВНИЦА", "ЖЕЛЕЗНЫЙ КОРЕНЬ", "МОРОЗНЫЙ ПЁС", "НЕБЕСНЫЙ ШАКАЛ", "ПЕПЕЛЬНЫЙ РЫЦАРЬ", "ВЛАДЫКА ПРИЛИВА", "ГРАНИТ", "НОЧНОЙ ЦВЕТ", "ГРОЗОВОЕ КРЫЛО", "СОЛНЕЧНЫЙ СТРАЖ", "ПУСТОТНЫЙ БОГОМОЛ", "РУНИЧЕСКИЙ МЕДВЕДЬ", "КРИСТАЛЛИС", "ЖНЕЦ СУМРАКА" };'
assert text.count(old_ids) == 1 and text.count(old_names) == 1, "Summon pool source changed"
text = text.replace(old_ids, new_ids).replace(old_names, new_names)
text = text.replace("Ids.Count(Owned) < 3", "Ids.Count(Owned) < 5")
text = text.replace("3 + CampaignProgress.HighestCompletedStage", "4 + CampaignProgress.HighestCompletedStage")
text = text.replace("Three free scrolls, then one for every newly cleared stage.", "Four free scrolls, then one for every newly cleared stage.")
menu.write_text(text, encoding="utf-8")

print("PASS: expanded 20 additional ScriptableObject fighters and connected catalog display/combat squad.")
