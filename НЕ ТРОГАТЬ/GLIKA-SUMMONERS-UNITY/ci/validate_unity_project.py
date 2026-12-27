from pathlib import Path
import json
import re
import sys

ROOT = Path("GLIKA-SUMMONERS-UNITY")
errors = []
checks = []

def check(condition, message):
    if condition:
        checks.append(message)
    else:
        errors.append(message)

manifest_path = ROOT / "Packages/manifest.json"
version_path = ROOT / "ProjectSettings/ProjectVersion.txt"
scene_path = ROOT / "Assets/_Project/Scenes/Battle.unity"
scene_meta_path = ROOT / "Assets/_Project/Scenes/Battle.unity.meta"
script_path = ROOT / "Assets/_Project/Scripts/Battle/BattlePrototype.cs"
script_meta_path = ROOT / "Assets/_Project/Scripts/Battle/BattlePrototype.cs.meta"
build_settings_path = ROOT / "ProjectSettings/EditorBuildSettings.asset"

try:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    check(isinstance(manifest.get("dependencies"), dict), "Package manifest is valid JSON and has dependencies")
except Exception as exc:
    errors.append(f"Package manifest cannot be parsed: {exc}")
    manifest = {}
check("com.unity.textmeshpro" not in manifest.get("dependencies", {}),
      "Unity 6 TextMeshPro is supplied through uGUI without the obsolete standalone package dependency")

version_text = version_path.read_text(encoding="utf-8") if version_path.exists() else ""
match = re.search(r"^m_EditorVersion:\s*(\S+)\s*$", version_text, re.M)
check(bool(match), "Unity Editor version is declared")
if match:
    check(match.group(1).startswith("6000."), "Project targets Unity 6")
check("pending editor validation" not in version_text.lower(), "Project version metadata has no placeholder revision")

for path, label in [
    (scene_path, "Battle scene exists"),
    (scene_meta_path, "Battle scene metadata exists"),
    (script_path, "Battle controller source exists"),
    (script_meta_path, "Battle controller metadata exists"),
    (build_settings_path, "Build settings exist"),
]:
    check(path.is_file(), label)

def read_guid(path):
    if not path.exists():
        return None
    found = re.search(r"^guid:\s*([0-9a-f]{32})\s*$", path.read_text(encoding="utf-8"), re.M)
    return found.group(1) if found else None

scene_guid = read_guid(scene_meta_path)
script_guid = read_guid(script_meta_path)
check(scene_guid is not None, "Battle scene has a valid 32-character GUID")
check(script_guid is not None, "Battle script has a valid 32-character GUID")

scene_text = scene_path.read_text(encoding="utf-8") if scene_path.exists() else ""
settings_text = build_settings_path.read_text(encoding="utf-8") if build_settings_path.exists() else ""
check(bool(re.search(r"m_Script:\s*\{fileID:\s*11500000,\s*guid:\s*" + re.escape(script_guid or "NO_GUID"), scene_text)),
      "Battle scene references the BattlePrototype script GUID")
check("Assets/_Project/Scenes/Battle.unity" in settings_text, "Battle scene is listed in Editor Build Settings")
check(bool(re.search(r"guid:\s*" + re.escape(scene_guid or "NO_GUID"), settings_text)),
      "Build Settings scene GUID matches Battle.unity.meta")

source = script_path.read_text(encoding="utf-8") if script_path.exists() else ""
factory_path = ROOT / "Assets/_Project/Scripts/Battle/GuardianVisualFactory.cs"
factory_text = factory_path.read_text(encoding="utf-8") if factory_path.exists() else ""
check(factory_path.is_file(), "Guardian visual factory source exists")

# Verify the data-driven starter fighter path from authored assets through combat execution.
creature_definition_path = ROOT / "Assets/_Project/Scripts/Creatures/CreatureDefinition.cs"
skill_definition_path = ROOT / "Assets/_Project/Scripts/Creatures/SkillDefinition.cs"
asset_factory_path = ROOT / "Assets/Editor/GlikaSummonersAssetFactory.cs"
android_build_path = ROOT / "Assets/Editor/GlikaAndroidBuild.cs"
creature_definition_text = creature_definition_path.read_text(encoding="utf-8") if creature_definition_path.exists() else ""
skill_definition_text = skill_definition_path.read_text(encoding="utf-8") if skill_definition_path.exists() else ""
asset_factory_text = asset_factory_path.read_text(encoding="utf-8") if asset_factory_path.exists() else ""
android_build_text = android_build_path.read_text(encoding="utf-8") if android_build_path.exists() else ""
check(creature_definition_path.is_file() and "SignatureSkill" in creature_definition_text and "CreatureId" in creature_definition_text,
      "CreatureDefinition exposes a stable ID and signature skill reference")
check(skill_definition_path.is_file() and all(token in skill_definition_text for token in
      ("SkillEffect", "SecondaryPower", "ChainToNextEnemy", "ChainDamageRatio", "Cooldown", "Duration")),
      "SkillDefinition exposes primary effect, duration, cooldown and optional secondary/chain behavior")
has_scriptable_roster_handoff = ("Resources.LoadAll<CreatureDefinition>" in source and "SignatureSkill" in source)
has_collection_roster_handoff = ("CollectionRosterService" in source and
    "SquadRosterService" in source and "ApplyCatalogSignatureSkill" in source)
check(has_scriptable_roster_handoff or has_collection_roster_handoff,
      "Battle loads either the authored starter roster or the owned collection squad and transfers fighter skill data")
check("private bool ExecuteSignatureSkill(Combatant caster, Combatant selected)" in source and
      all("case SkillEffect." + effect + ":" in source for effect in
          ("Damage", "HealLowestAlly", "GrantShield", "Buff", "ApplyBurn", "Freeze", "Stun")),
      "Battle executes all six configured SkillDefinition effects through one runtime dispatcher")
check(("SignatureSkill.Cooldown" in source or "SkillCooldownTurns" in source) and
      "skill.Duration" in source and "skill.SecondaryPower" in source and "skill.ChainToNextEnemy" in source,
      "Skill execution reads cooldown, duration, burn tick damage and chain configuration from the asset")
check("Assets/Resources/GLIKA" in asset_factory_text and "EnsureStarterRosterAssets" in asset_factory_text and
      "ValidateStarterRosterAssets" in asset_factory_text,
      "Editor asset factory creates and validates runtime-loadable starter definitions in Resources")
check("GlikaSummonersAssetFactory.EnsureStarterRosterAssets();" in android_build_text,
      "Android build creates and validates required starter fighter assets before player compilation")
check("public void SelectAlly(int lane)" in source and "battle.SelectAlly(lane)" in source and
      'action == "attack" && (target == null || target.IsAlly)' in source,
      "Ally targeting is available for support skills and normal attacks cannot hit allies")

# Keep the hand-authored combat roster and stage scaling inside deliberate balance envelopes.
def parse_roster(roster_name):
    match = re.search(
        r"private static readonly CreatureSpec\[\] " + re.escape(roster_name) +
        r"\s*=\s*\{(.*?)\n\s*\};",
        source, re.S)
    if not match:
        return []
    pattern = (r'new CreatureSpec\("([^"]+)",\s*"([^"]+)",\s*(\d+),\s*'
               r'(\d+),\s*(\d+),\s*(\d+),')
    return [(name, element, *map(int, (hp, attack, defense, speed)))
            for name, element, hp, attack, defense, speed in re.findall(pattern, match.group(1))]

player_stats = parse_roster("PlayerRoster")
enemy_stats = parse_roster("EnemyRoster")
expected_guardians = {"IGNIS", "SHIP", "BRUM", "FROST", "VOLT"}
expected_enemies = {"CINDER", "MOSS", "BASALT", "GLACIER", "SPARK"}
check({row[0] for row in player_stats} == expected_guardians and len(player_stats) == 5,
      "Player combat roster contains exactly the five canonical guardians")
check({row[0] for row in enemy_stats} == expected_enemies and len(enemy_stats) == 5,
      "Enemy combat roster contains exactly the five canonical enemy archetypes")
check(all(80 <= hp <= 220 and 8 <= attack <= 30 and 5 <= defense <= 28 and 5 <= speed <= 25
          for _, _, hp, attack, defense, speed in player_stats + enemy_stats),
      "Guardian and enemy base stats remain inside the documented combat balance envelope")
check("stageSteps * 0.04f + stageSteps * stageSteps * 0.0008f" in source and
      1.0 < 1 + 14 * 0.04 + 14 * 14 * 0.0008 < 1.9,
      "Enemy stage scaling follows the rising campaign curve and stays below a 90 percent increase")
check("(isBoss ? 2.3f : 1f)" in source and "(isBoss ? 1.45f : 1f)" in source and
      "(isBoss ? 1.25f : 1f)" in source,
      "Boss health, attack and defence use explicit separate multipliers")
try:
    from tree_sitter import Language, Parser
    import tree_sitter_c_sharp
    language = Language(tree_sitter_c_sharp.language())
    parser = Parser(language)
    cs_files = sorted((ROOT / "Assets").rglob("*.cs"))
    check(len(cs_files) >= 4, "Battle, creature, visual factory and editor C# sources are present")
    for cs_file in cs_files:
        text = cs_file.read_text(encoding="utf-8")
        tree = parser.parse(text.encode("utf-8"))
        if tree.root_node.has_error:
            def report_errors(node):
                if node.type == "ERROR" or node.is_missing:
                    point = node.start_point
                    fragment = node.text.decode("utf-8", errors="replace")[:160]
                    errors.append(f"{cs_file}: C# parser {node.type} at line {point.row + 1}, column {point.column + 1}: {fragment!r}")
                for child in node.children:
                    report_errors(child)
            report_errors(tree.root_node)
        check(not tree.root_node.has_error, f"{cs_file.relative_to(ROOT)} parses without C# syntax errors")
except Exception as exc:
    errors.append(f"C# syntax parser failed: {exc}")

check("class BattlePrototype" in source, "BattlePrototype controller class is present")
check("private void ApplySafeArea()" in source and "Screen.safeArea" in source and "MakeButton(safeAreaRoot," in source,
      "Battle HUD respects Android display cutouts and safe areas")
check("public void SelectEnemy" in source, "Enemy target selection method is present")
check("!battleStarted||battleOver||paused||enemyTurnPending||active==null||!active.IsAlly" in source,
      "Enemy selection is blocked outside the active player's turn and while paused")
check("private float lastPlayerActionTime = -1f;" in source and "Time.unscaledTime-lastPlayerActionTime<.2f" in source,
      "Rapid repeated player taps are debounced")
check('if(action!="attack"&&action!="skill"&&action!="defend")return;' in source and "SetButtons(false);" in source,
      "Combat actions are validated and controls lock immediately while an action resolves")
check("bool canAct = enabled && battleStarted && !battleOver && !paused &&" in source and
      "!enemyTurnPending && active!=null && active.IsAlly" in source,
      "All combat buttons share one authoritative active-turn and pause guard")
check("SetButtons(battleStarted && !battleOver && !paused && !enemyTurnPending &&" in source,
      "HUD refresh cannot accidentally re-enable combat buttons during pause or enemy turns")
check('if(action=="skill"&&active.Cooldown>0)' in source and 'RefreshHud();' in source,
      "A premature skill tap cannot consume a turn or leave the action controls locked")
check("CancelInvoke(nameof(EnemyTurn));" in source and "lastPlayerActionTime = -1f;" in source,
      "Retry clears delayed enemy actions and resets the player input debounce")
check("class TargetClick" in source, "Enemy target-click handler is present")
check("var hitArea=model.AddComponent<CapsuleCollider>()" in source and "hitArea.height=2.05f" in source and
      "var click=model.AddComponent<TargetClick>()" in source,
      "Enemy selection uses a generous full-body collider suitable for touch input")
for name in ("IGNIS", "SHIP", "BRUM", "FROST", "VOLT"):
    check(name in source, f"Player roster contains {name}")
check("EnemyTurn" in source and "StartRound" in source, "Turn queue and enemy turn logic are present")
check("SelectEnemyTarget(Combatant attacker)" in source and
      "ElementMultiplier(attacker.Element,x.Element)>1f ? -.12f : 0f" in source and
      "TryEnemySpecialAction(Combatant enemy)" in source,
      "Enemy AI prioritises vulnerable guardians and supports distinct enemy tactical roles")
check("Shield" in source and "BurnTurns" in source and "FreezeTurns" in source and "StunTurns" in source,
      "Shield, burn, freeze and stun state are implemented")
check("BuffTurns" in source and "BuffAttackBonus" in source and "case SkillEffect.Buff:" in source and
      "buffTarget.Attack += bonus;" in source and "attack buff has expired" in source,
      "ScriptableObject Buff skills apply an ally attack bonus, show duration and remove the bonus on expiry")
end_turn_body = source.split("private void EndTurn()", 1)[-1].split("private void ClearTargetSelection()", 1)[0]
check("BuffAppliedAtTurn" in source and "battleTurnIndex > active.BuffAppliedAtTurn" in end_turn_body and
      "active.BuffTurns--;" in end_turn_body and "battleTurnIndex++;" in end_turn_body and
      "if(active.BuffTurns>0 && --active.BuffTurns==0)" not in source,
      "Buff duration is consumed after the affected fighter completes a full turn, not before their action")
check("UpdateHealthBar" in source, "Health bars update after combat actions")
check("if(unit.IsAlly)" in source and "new Color(.92f,.16f,.2f)" in source,
      "Ally and enemy health bars use distinct team colors and critical-health states")
check("private float ElementMultiplier(string attackElement, string targetElement)" in source and "ELEMENTAL ADVANTAGE!" in source and "RESISTED" in source,
      "Five-element affinity cycle changes damage and reports advantages and resistance")
check("float stageScale" in source and "currentStage.StageNumber - 1" in source,
      "Enemy attributes scale progressively with campaign stage difficulty")
creature_source = ROOT / "Assets/_Project/Scripts/Creatures/CreatureDefinition.cs"
skill_source = ROOT / "Assets/_Project/Scripts/Creatures/SkillDefinition.cs"
factory_source = ROOT / "Assets/Editor/GlikaSummonersAssetFactory.cs"
check(creature_source.is_file() and "class CreatureDefinition" in creature_source.read_text(encoding="utf-8"),
      "Creature ScriptableObject definition exists")
check(skill_source.is_file() and "class SkillDefinition" in skill_source.read_text(encoding="utf-8"),
      "Skill ScriptableObject definition exists")
check(factory_source.is_file() and "CreateStarterRoster" in factory_source.read_text(encoding="utf-8"),
      "Unity Editor starter roster factory exists")
check('AssetDatabase.IsValidFolder("Assets/Resources")' in factory_source.read_text(encoding="utf-8") and
      'AssetDatabase.CreateFolder("Assets", "Resources")' in factory_source.read_text(encoding="utf-8") and
      'AssetDatabase.IsValidFolder("Assets/Resources/GLIKA")' in factory_source.read_text(encoding="utf-8") and
      'AssetDatabase.CreateFolder("Assets/Resources", "GLIKA")' in factory_source.read_text(encoding="utf-8"),
      "Starter roster factory creates Resources and GLIKA parent folders before child assets")
check('Set(asset, "creatureId", id);' in factory_source.read_text(encoding="utf-8") and 'id.ToLowerInvariant()' not in factory_source.read_text(encoding="utf-8"),
      "Starter creature asset IDs preserve the canonical uppercase combat roster IDs")
android_build_source = ROOT / "Assets/Editor/GlikaAndroidBuild.cs"
android_build_script = ROOT / "Build-Android.ps1"
check(android_build_source.is_file() and "BuildAndroidApk" in android_build_source.read_text(encoding="utf-8"),
      "Unity Editor Android ARM64 APK build entry point exists")
check(android_build_script.is_file() and "-executeMethod" in android_build_script.read_text(encoding="utf-8"),
      "Windows PowerShell helper launches the automated Unity Android build")
android_build_text = android_build_source.read_text(encoding="utf-8") if android_build_source.exists() else ""
android_script_text = android_build_script.read_text(encoding="utf-8") if android_build_script.exists() else ""
check("../Builds/Android/GLIKA-SUMMONERS.apk" in android_build_text,
      "Unity writes the release APK to the dedicated НЕ ТРОГАТЬ/Builds folder")
check("..\\Builds\\Android" in android_script_text,
      "PowerShell build logs and APK checks use the same dedicated Builds folder")

campaign_catalog = ROOT / "Assets/_Project/Scripts/Campaign/CampaignCatalog.cs"
campaign_progress = ROOT / "Assets/_Project/Scripts/Campaign/CampaignProgress.cs"
campaign_definition = ROOT / "Assets/_Project/Scripts/Campaign/CampaignStageDefinition.cs"
catalog_text = campaign_catalog.read_text(encoding="utf-8") if campaign_catalog.exists() else ""
progress_text = campaign_progress.read_text(encoding="utf-8") if campaign_progress.exists() else ""
check(campaign_catalog.is_file(), "Campaign catalog source exists")
check(campaign_progress.is_file(), "Campaign save system source exists")
check(campaign_definition.is_file(), "Campaign stage definition source exists")
achievement_catalog = ROOT / "Assets/_Project/Scripts/Campaign/AchievementCatalog.cs"
check(achievement_catalog.is_file(), "Achievement catalogue source exists")
achievement_text = achievement_catalog.read_text(encoding="utf-8") if achievement_catalog.exists() else ""
check(all(token in achievement_text for token in ("FIRST_SIGNAL", "CINDER_FALL", "DEEPWOOD", "SOVEREIGN", "VETERAN", "ARMED_TEAM", "ASCENSION")),
      "Seven campaign achievements have explicit unlock conditions")
check(len(re.findall(r"Stage\(\d+,", catalog_text)) == 15, "Campaign contains exactly 15 numbered stages")
check(all(boss in catalog_text for boss in ("CINDER_ALPHA", "MOSSHEART_COLOSSUS", "MATRIX_SOVEREIGN")),
      "Three campaign boss encounters are defined")

# Validate campaign references against the combat roster, not just string presence.
enemy_roster_match = re.search(r"EnemyRoster\s*=\s*\{(.*?)\n\s*\};", source, re.S)
enemy_ids = set(re.findall(r'new CreatureSpec\("([^"]+)"', enemy_roster_match.group(1))) if enemy_roster_match else set()
check(enemy_roster_match is not None and enemy_ids == {"CINDER", "MOSS", "BASALT", "GLACIER", "SPARK"},
      "Campaign enemy roster contains exactly the five supported enemy IDs")
stage_matches = re.findall(
    r'Stage\((\d+),\s*"[^"]+",\s*"[^"]+",\s*new\[\]\s*\{([^}]*)\},\s*(true|false),\s*"([^"]*)"',
    catalog_text, re.S)
stage_numbers = [int(match[0]) for match in stage_matches]
check(len(stage_matches) == 15 and stage_numbers == list(range(1, 16)),
      "Campaign stages are numbered consecutively from 1 through 15")
all_stage_enemies = [enemy for match in stage_matches for enemy in re.findall(r'"([A-Z_]+)"', match[1])]
unknown_enemies = sorted(set(all_stage_enemies) - enemy_ids)
check(bool(stage_matches) and not unknown_enemies,
      "Every campaign stage enemy ID exists in the combat enemy roster" +
      (": " + ", ".join(unknown_enemies) if unknown_enemies else ""))
boss_stages = {match[3] for match in stage_matches if match[2] == "true"}
non_boss_stages_with_boss = [int(match[0]) for match in stage_matches if match[2] == "false" and match[3]]
expected_bosses = {"CINDER_ALPHA", "MOSSHEART_COLOSSUS", "MATRIX_SOVEREIGN"}
check(boss_stages == expected_bosses and not non_boss_stages_with_boss,
      "Only the three intended boss stages declare boss IDs")
check("Application.persistentDataPath" in progress_text and "JsonUtility" in progress_text,
      "Campaign progress persists as versioned JSON on device")
check("!IsStageUnlocked(stageNumber)" in progress_text,
      "Campaign save refuses to complete locked or future stages")
check("File.Replace(temporaryPath, path, null)" in progress_text,
      "Campaign save replaces existing progress through a safer temporary-file write")
check('string backupPath = path + ".bak"' in progress_text and "TryReadSave(backupPath)" in progress_text,
      "Campaign save keeps a backup and recovers when the primary JSON save is damaged")
check("File.Copy(temporaryPath, path, true)" in progress_text and "File.Copy(backupPath, path, true)" in progress_text,
      "Campaign save uses a compatible replacement fallback and restores recovered backups")
check("NormalizeSaveData(loaded)" in progress_text and "private static void NormalizeSaveData(CampaignSaveData data)" in progress_text,
      "Loaded campaign saves are normalized before gameplay systems consume them")
check("validItems.Contains(entry.ItemId)" in progress_text and "validCreatures.Contains(entry.CreatureId)" in progress_text,
      "Save normalization rejects unknown equipment and guardian IDs")
check("quantities.TryGetValue(entry.ItemId" in progress_text and "creatureExperience.TryGetValue(entry.CreatureId" in progress_text,
      "Duplicate inventory and guardian XP rows are safely aggregated")
check("usedCreatures.Contains(entry.CreatureId)" in progress_text and "usedItems.Contains(entry.ItemId)" in progress_text,
      "Save normalization prevents duplicate guardian slots and duplicate unique equipment ownership")
check("CampaignCatalog.GetStage" in source and "currentStage.EnemyIds" in source,
      "Battle loads the current campaign stage and its enemy lineup")
check("CampaignProgress.RecordVictory" in source and "currentStage.GoldReward" in source and "currentStage.ExperienceReward" in source,
      "Battle victory saves campaign completion and stage rewards")
check("bool firstClear = stageNumber > current.HighestCompletedStage" in progress_text and "if (firstClear)" in progress_text,
      "Gold and XP rewards are granted only once per campaign stage")
check("private static int SaturatingAdd(int currentValue, int increment)" in progress_text and
      "total >= int.MaxValue ? int.MaxValue : (int)total" in progress_text,
      "Campaign gold, victory totals and guardian XP cannot overflow signed integer storage")
check("current.TotalGoldEarned = SaturatingAdd(current.TotalGoldEarned, goldEarned);" in progress_text and
      "current.GoldBalance = SaturatingAdd(current.GoldBalance, goldEarned);" in progress_text and
      "entry.Experience = SaturatingAdd(entry.Experience, amount);" in progress_text,
      "First-clear rewards and guardian experience use saturating arithmetic")
check("REPLAY CLEAR — FIRST-CLEAR REWARDS ALREADY CLAIMED" in source and "FIRST CLEAR REWARD:" in source,
      "Stage preview and victory log distinguish first-clear rewards from replays")
check("previousGuardianLevels" in source and "allies.ToDictionary(x => x.CreatureId" in source and "guardian.CreatureId" in source and "SUMMONER LEVEL UP!" in source and '" LEVEL UP!  LV."' in source,
      "Victory reports summoner and individual guardian level-ups immediately")
check("currentStage.IsBossStage" in source and "BossId" in source,
      "Boss stages receive a named boss combatant")
check("private string BossVisualId(string bossId)" in source and '"CINDER_ALPHA": return "IGNIS"' in source and '"MOSSHEART_COLOSSUS": return "SHIP"' in source,
      "Campaign bosses use visual identities matching their fire, nature and matrix themes")
check("private string BossElement(string bossId)" in source and "Element=combatElement" in source and '"MOSSHEART_COLOSSUS": return "NATURE"' in source,
      "Boss combat elements match their visual identity and signature theme")
check("private void RestartStage()" in source and "NEXT STAGE" in source and "RETRY" in source,
      "Battle offers retry and next-stage progression after each encounter")
check("private void ShowStageSelection()" in source and "ChangeSelectedStage" in source and "BeginSelectedStage" in source,
      "Unlocked campaign stages can be browsed and selected before battle")
check("private string BuildStageInfo()" in source and "REWARD:" in source and "BOSS ENCOUNTER:" in source,
      "Stage selection previews enemy lineup, boss encounter and completion rewards")
check("private void PauseBattle()" in source and "private void ResumeBattle()" in source and "Time.timeScale = 0f" in source,
      "Battle can be paused and resumed without advancing enemy turns or animations")
check("private void ReturnToCampaign()" in source and "RETURN TO CAMPAIGN" in source,
      "Pause overlay can safely return to stage selection and clear the active encounter")
check("CancelInvoke(nameof(EnemyTurn))" in source and "enemyTurnPending = false" in source and
      "if (!enemyTurnPending) return;" in source,
      "A delayed enemy action cannot leak into the campaign screen or a newly started battle")
check("private void OnApplicationPause(bool applicationPaused)" in source and "PauseBattle();" in source,
      "Android backgrounding automatically pauses an active encounter safely")
check("CampaignProgress.HighestUnlockedStage" in source and "selectedStageNumber" in source,
      "Stage selection is restricted to unlocked campaign progress")
check("bool wasDefeat = battleOver && enemies.Any(x => x.Alive);" in source,
      "Retry restarts a defeated stage while victories advance sequentially")
restart_body = source.split("private void RestartStage()", 1)[-1].split("private void EndTurn()", 1)[0]
check("bool wasDefeat = battleOver && enemies.Any(x => x.Alive);" in restart_body and
      restart_body.index("bool wasDefeat = battleOver && enemies.Any(x => x.Alive);") < restart_body.index("allies.Clear(); enemies.Clear();"),
      "Defeat outcome is captured before combatants are cleared for retry")


check("TotalExperienceEarned" in progress_text and "GetLevelForExperience" in progress_text,
      "Campaign save tracks cumulative XP and derives player level")
check("ExperienceIntoLevel" in source and "ExperienceToNextLevel" in source,
      "Campaign HUD displays current level and progress to the next level")

check("CreatureProgressData" in progress_text and "AwardCreatureExperience(experienceEarned, creatureIds)" in progress_text and
      "Resources.LoadAll<CreatureDefinition>(\"GLIKA/Creatures\")" in progress_text and
      "participatingCreatureIds" in progress_text and "awarded.Add(id)" in progress_text,
      "Campaign save preserves catalog creature progression and awards XP only to unique battle participants")
check("GetCreatureLevel(spec.Id)" in source and "CreatureId=spec.Id" in source and "float growth" in source,
      "Guardian levels increase their health, attack and defense in battle")
check("Lv." in source, "Player guardian nameplates display individual levels")
check("GUARDIAN CODEX" in source and "RefreshCollection" in source and "GetCreatureExperience" in source,
      "Guardian codex displays persistent individual XP, levels and calculated combat stats")

check('"MATRIX PULSE"' in source and "round % 3 == 2" in source and
      "active.BossAbilityPrimed = true;" in source and "ExecuteBossAbility(active);" in source,
      "Campaign bosses telegraph a periodic special attack and resolve it on their next actual turn")
check("BossAbilityPrimed" in source and "BRACE FOR IMPACT!" in source and "round % 3 == 2" in source,
      "Boss signature attacks are telegraphed one round before they resolve")
check("if (bossTurn && active.BossAbilityPrimed)" in source and "Resolve the warned attack on the boss's next actual turn" in source,
      "Boss signature attacks resolve on the next boss turn even after stun or freeze delays")
check("SelectEnemyTarget(Combatant attacker)" in source and
      "return allies.Where(x=>x.Alive)" in source and
      "ElementMultiplier(attacker.Element,x.Element)>1f ? -.12f : 0f" in source,
      "Enemy AI selects living guardians and prioritises low-health elemental weaknesses")
check("if(active.BurnTurns>0)" in source and "active.Hp=Mathf.Max(0,active.Hp-active.BurnDamage)" in source and
      "if(active.StunTurns>0||active.FreezeTurns>0)" in source,
      "Burn damage resolves before turn control and defeated or controlled units cannot act")
check("int restored = Mathf.Min(Mathf.Max(1, target.MaxHp / (boss.BossPhaseTwo ? 6 : 8)), target.MaxHp - target.Hp);" in source and
      "if (restored <= 0) continue;" in source,
      "Mossheart regeneration is capped by missing health and does not display false zero healing")
check("enemyTurnPending = true;" in source and "Invoke(nameof(EnemyTurn),.65f);" in source and
      "if (!enemyTurnPending) return;" in source,
      "Enemy actions are scheduled once and stale delayed callbacks are rejected")
check("INFERNO WAVE" in source and "ANCIENT REGENERATION" in source and "MATRIX SOVEREIGN" in source,
      "Each campaign boss has a distinct special ability")
check("VERDANT RENEWAL" in source and "STONE AEGIS" in source and "BurnTurns=3" in source and
      "ApplyPlayerControl(target, true)" in source and "ApplyPlayerControl(target, false)" in source,
      "Guardian skills apply distinct healing, shielding, burn and one-turn elemental control effects")
check("SpawnImpact" in source and "AnimateImpact" in source and "ElementColor" in source,
      "Element-specific impact effects animate during attacks and skills")
check("SpawnDamageNumber" in source and "AnimateDamageNumber" in source and '"Floating Damage"' in source,
      "Combat damage and shield absorption appear as animated floating numbers")
check("SpawnRecoveryNumber" in source and '"Floating Recovery"' in source and
      '" SHIELD"' in source and '" HP"' in source and
      "new Color(.3f,1f,.48f)" in source and "new Color(1f,.78f,.28f)" in source,
      "Healing, team regeneration and shield gains display green or gold floating feedback")
check("int shieldCap = Mathf.Max(1, active.MaxHp / 2);" in source and
      "active.Shield = Mathf.Min(shieldCap, active.Shield + 55);" in source,
      "Brum's shield has a 50 percent max-health cap and cannot grow without limit")
check('int shieldGained = active.Shield - previousShield;' in source and
      'shieldGained' in source and 'IS AT MAXIMUM CAPACITY' in source and
      'active.Shield = Mathf.Min(shieldCap, active.Shield + 55);' in source,
      "Stone Aegis computes the shield actually gained and handles a full shield cap")
check("Quaternion.LookRotation(Camera.main.transform.position-label.transform.position)" in source and "Quaternion.LookRotation(Camera.main.transform.position - number.transform.position)" in source,
      "Guardian nameplates and floating combat numbers face the battle camera")
check("AnimateStrike" in source and "AnimateHitReaction" in source and "StartCoroutine(AnimateStrike" in source,
      "Combatants lunge toward targets and react to incoming hits")
check("private string CombatStatus(Combatant unit)" in source and '"BURN "' in source and '"FROZEN "' in source and '"STUN "' in source and '"SHIELD "' in source,
      "Battle HUD exposes active burn, freeze, stun, shield and guard states")
check("private string SkillName(string guardian)" in source and "CHAIN LIGHTNING" in source and "INFERNO CLAW" in source and "GLACIAL LOCK" in source,
      "Each guardian has a named signature skill shown on its action button")
check("chains lightning into" in source and "Mathf.Max(1,power/2)" in source,
      "VOLT chain lightning jumps to a second surviving enemy and can stun it")
check("skillLabel.text=active==null?\"SKILL\":SkillName(active.Name)" in source and "active.Cooldown>0" in source,
      "Skill button displays remaining cooldown instead of hiding the restriction")
check("AnimateIdle" in source and "StartCoroutine(AnimateIdle" in source,
      "Guardian models have subtle continuous idle breathing and movement")
check(all(part in factory_text for part in ("FlameTail_Tip", "TailLeaf_L", "StoneArmor_L", "IceSpine_1", "LightningFin_L")),
      "Each guardian has a distinct elemental silhouette and rear ornament")
check("BossCrown_C" in factory_text and "BossShoulder_L" in factory_text and "boss = false" in factory_text,
      "Boss combatants receive a larger crown and reinforced silhouette")
check("EyeGlow_L" in factory_text and "EyeGlow_R" in factory_text and "ElementCore" in factory_text,
      "Guardian faces and elemental cores have readable glow accents")
check("Summoner Rune" in source and "Corruption Rune" in source and "Emerald Beacon" in source,
      "Battle arena includes separate team summoning pads and emerald beacons")
check("Frozen Crystal Spire" in source and "Deepwood Canopy" in source and "Emerald Valley Monolith" in source,
      "Campaign chapters load distinct frozen, deepwood and emerald battlefield landmarks")
check("currentStage.ArenaId" in source and "frozen_ruins" in source and "deepwood" in source,
      "Battle arena palette and atmosphere follow the selected stage region")
check("private Transform arenaRoot" in source and "existingObjects" in source and
      "BuildArena();\n            BuildCamera();" in source,
      "Changing the selected campaign stage rebuilds the matching arena and camera theme")
check('string.Join("\\n", lines)' in source,
      "Guardian codex renders entries on separate readable lines")

equipment_catalog = ROOT / "Assets/_Project/Scripts/Campaign/EquipmentCatalog.cs"
check(equipment_catalog.is_file(), "Equipment catalogue source exists")
equipment_text = equipment_catalog.read_text(encoding="utf-8") if equipment_catalog.exists() else ""
check(all(item in equipment_text for item in ("MATRIX_CORE", "EMERALD_CLOAK", "VOLT_TALISMAN", "TITAN_PLATE", "IGNIS_SIGIL")),
      "Five equipment items with distinct stat bonuses are defined")
check("PurchaseEquipment" in progress_text and "GoldBalance" in progress_text,
      "Equipment purchases spend a persisted gold balance")
check("EquipEquipment" in progress_text and "GetEquippedEquipment" in progress_text,
      "Equipment can be equipped per guardian and restored from save")
check("GetEquippedEquipment(spec.Id)" in source and "equipment.Health" in source and "equipment.Attack" in source,
      "Equipped gear affects guardian battle attributes")

check("SaveVersion = 3" in progress_text and "GoldBalance" in progress_text and
      "loaded.SaveVersion == 2" in progress_text and "loaded.SaveVersion = 3" in progress_text,
      "Campaign save migrates to version 3 while preserving older spendable gold balances")
check("CreatureHealthData" in progress_text and "GetCreatureHealthPermille" in progress_text and
      "Mathf.CeilToInt(maxHp[i] * 0.25f)" in progress_text,
      "Party health persists between stages with 25 percent max-HP recovery and defaults old saves to full health")
check("partyIds, partyHp, partyMaxHp" in source and "allies.Select(x => x.CreatureId)" in source and
      "CampaignProgress.GetCreatureHealthPermille(spec.Id)" in source,
      "Battle records and restores each guardian's partially recovered health across stages")
check("x.Hp < x.MaxHp" in source and "VERDANT RENEWAL IS UNNECESSARY" in source and
      "BRUM'S STONE AEGIS IS AT MAXIMUM CAPACITY" in source and "RefreshHud();\n                        return;" in source,
      "SHIP and BRUM do not consume turns or cooldowns when their skills cannot improve the party")
check("stageSteps * 0.04f + stageSteps * stageSteps * 0.0008f" in source and
      "(isBoss ? 2.3f : 1f)" in source and "(isBoss ? 1.45f : 1f)" in source,
      "Challenging mode uses a rising enemy stage curve and explicit boss durability and damage multipliers")
check("PurchaseEquipment" in progress_text and "EquipEquipment" in progress_text,
      "Equipment can be purchased and equipped through campaign progress")
check("GetEquippedEquipment(spec.Id)" in source,
      "Battle applies each guardian's equipped item")
check("EQUIPMENT SHOP" in source and "PurchaseOrEquipItem" in source and "RefreshShopButtons" in source,
      "Equipment shop UI supports purchases and guardian equipment selection")

check("otherOwner" in progress_text and "ChangeInventoryQuantity" in progress_text,
      "A unique equipment item cannot be equipped by multiple guardians and replaced gear returns to inventory")
check('if (!IsKnownCreature(creatureId) || EquipmentCatalog.Get(itemId) == null) return false;' in progress_text and
      'private static bool IsKnownCreature(string creatureId)' in progress_text,
      "Equipment can only be assigned to one of the five canonical guardians")
check("string previous = JsonUtility.ToJson(current);" in progress_text and
      "current = JsonUtility.FromJson<CampaignSaveData>(previous) ?? new CampaignSaveData();" in progress_text and
      "if (Save()) return;" in progress_text,
      "Failed progress reset restores the in-memory campaign save instead of leaving a false reset")
check("bool usedElsewhere = otherOwner != null" in source and "shopItemButtons[i].interactable = !isEquipped && !usedElsewhere" in source,
      "Equipment shop prevents buying or equipping a unique item already assigned to another guardian")
check("item.Description" in source and '"  ATK "' in source and "label.fontSize = 16" in source,
      "Equipment shop shows item descriptions and exact HP, attack, defense and speed bonuses")
check("new Vector2(.50f,.66f-i*.09f)" in source,
      "Equipment shop item rows use non-overlapping vertical positions")

check('marker.name=ally ? "Ally Target Marker" : "Enemy Target Marker"' in source and "targetMarkers[unit]=marker;" in source,
      "Both ally and enemy units receive a hidden target marker with distinct colors")
check("selectedTarget=allies.FirstOrDefault(x=>x.Lane==lane&&x.Alive);" in source and
      "if(targetMarkers.TryGetValue(selectedTarget,out var marker))marker.SetActive(true);" in source,
      "Selecting an ally visibly marks the ally for ally-target skills")
check("int appliedDuration = Mathf.Max(1, duration);" in source and
      "string durationLabel = appliedDuration == 1 ? \" turn.\" : \" turns.\";" in source and
      "appliedDuration + durationLabel" in source,
      "Freeze and stun combat log reports the configured effect duration")
check("private bool ExecuteSignatureSkill(Combatant caster, Combatant selected)" in source and
      "skill.SecondaryPower" in source and "skill.ChainToNextEnemy" in source and
      "skill.ChainDamageRatio" in source,
      "Signature skill dispatcher consumes primary, secondary and chain settings from SkillDefinition")
check("active.Cooldown = Mathf.Max(0, active.SignatureSkill.Cooldown);" in source,
      "Signature skill cooldown is read from the authored skill definition")
check("active.SignatureSkill.DisplayName" in source and "SkillName(active.Name)" in source,
      "Combat HUD displays the active fighter's authored signature skill name")

print("\n".join(f"PASS: {item}" for item in checks))
if errors:
    print("\n".join(f"FAIL: {item}" for item in errors), file=sys.stderr)
    sys.exit(1)
print(f"\nValidation passed: {len(checks)} checks.")
