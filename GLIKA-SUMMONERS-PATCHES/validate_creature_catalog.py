#!/usr/bin/env python3
"""Static validation for the GLIKA: SUMMONERS creature catalog and summon odds.

This validator deliberately accepts a partial draft catalog (currently 30/1000),
while enforcing the declared batch totals and the eventual 1000-unit target.
It does not run Unity, modify assets, or perform a game build.
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CATALOG_PATH = ROOT / "Data" / "CreatureCatalog.v1.json"
ODDS_PATH = ROOT / "Data" / "SummonProbabilities.v1.json"
ART_PATH = ROOT / "Art"
RARITY_CODES = {
    "Common": "CMN",
    "Uncommon": "UNC",
    "Rare": "RAR",
    "Epic": "EPC",
    "Legendary": "LGD",
}
EXPECTED_TARGET = {
    "Common": 500,
    "Uncommon": 280,
    "Rare": 150,
    "Epic": 60,
    "Legendary": 10,
}
EXPECTED_CLASSES = {
    "Defender", "Warrior", "Ranger", "Mage",
    "Healer", "Assassin", "Summoner", "Commander",
}
EXPECTED_FACTIONS = {
    "Crownward", "Wildborn", "Stoneforged", "Arcanum", "Umbral",
}
EXPECTED_ELEMENTS = {"Fire", "Water", "Earth", "Air"}


class ValidationError(Exception):
    pass


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValidationError(message)


def load_json(path: Path) -> dict:
    require(path.is_file(), f"Missing file: {path}")
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValidationError(f"Invalid JSON in {path}: {exc}") from exc
    require(isinstance(value, dict), f"Top-level JSON value must be an object: {path}")
    return value


def validate_catalog(data: dict) -> int:
    require(data.get("schemaVersion") == 1, "Unsupported catalog schemaVersion")
    require(data.get("catalogId") == "GLIKA_SUMMONERS_CREATURE_CATALOG", "Unexpected catalogId")
    require(data.get("targetRoster", {}).get("total") == 1000, "Target roster must be 1000")
    target = data["targetRoster"].get("rarityCounts", {})
    require(target == EXPECTED_TARGET, f"Target rarity counts mismatch: {target}")
    require(sum(target.values()) == 1000, "Target rarity counts must sum to 1000")

    enums = data.get("enums", {})
    for key, expected in (
        ("rarities", set(RARITY_CODES)),
        ("classes", EXPECTED_CLASSES),
        ("factions", EXPECTED_FACTIONS),
        ("elements", EXPECTED_ELEMENTS),
    ):
        values = enums.get(key)
        require(isinstance(values, list), f"enums.{key} must be an array")
        require(len(values) == len(set(values)), f"Duplicate value in enums.{key}")
        require(set(values) == expected, f"Unexpected values in enums.{key}: {values}")

    creatures = data.get("creatures")
    require(isinstance(creatures, list) and creatures, "creatures must be a non-empty array")
    creature_ids: set[str] = set()
    skill_ids: set[str] = set()
    counts: Counter[str] = Counter()

    for index, creature in enumerate(creatures):
        label = f"creatures[{index}]"
        require(isinstance(creature, dict), f"{label} must be an object")
        cid = creature.get("id")
        require(isinstance(cid, str), f"{label}.id must be a string")
        require(re.fullmatch(r"GLK-(CMN|UNC|RAR|EPC|LGD)-\d{3}", cid) is not None,
                f"{label} has invalid stable ID: {cid}")
        require(cid not in creature_ids, f"Duplicate creature ID: {cid}")
        creature_ids.add(cid)

        rarity = creature.get("rarity")
        require(rarity in RARITY_CODES, f"{cid}: unknown rarity {rarity}")
        require(cid.startswith(f"GLK-{RARITY_CODES[rarity]}-"),
                f"{cid}: ID rarity prefix does not match {rarity}")
        counts[rarity] += 1

        require(isinstance(creature.get("name"), str) and creature["name"].strip(),
                f"{cid}: missing display name")
        art_file = ART_PATH / (creature["name"] + ".png")
        require(art_file.is_file(), f"{cid}: missing owner-provided creature artwork {art_file.name}")
        require(creature.get("faction") in EXPECTED_FACTIONS, f"{cid}: invalid faction")
        require(creature.get("class") in EXPECTED_CLASSES, f"{cid}: invalid class")
        require(creature.get("element") in EXPECTED_ELEMENTS, f"{cid}: invalid element")

        stats = creature.get("stats")
        require(isinstance(stats, dict), f"{cid}: stats must be an object")
        for stat in ("hp", "attack", "defense", "speed"):
            value = stats.get(stat)
            require(type(value) is int and value > 0, f"{cid}: {stat} must be a positive integer")

        skill = creature.get("signatureSkill")
        require(isinstance(skill, dict), f"{cid}: missing signatureSkill")
        sid = skill.get("id")
        require(isinstance(sid, str) and sid.strip(), f"{cid}: missing skill ID")
        require(sid not in skill_ids, f"Duplicate skill ID: {sid}")
        skill_ids.add(sid)
        require(isinstance(skill.get("name"), str) and skill["name"].strip(),
                f"{cid}: missing skill name")
        require(isinstance(skill.get("effect"), str) and skill["effect"].strip(),
                f"{cid}: missing skill effect")
        require(isinstance(skill.get("targetRule"), str) and skill["targetRule"].strip(),
                f"{cid}: missing skill targetRule")
        effect = skill["effect"]
        target_rule = skill["targetRule"]
        role_effect = {"Healer": "Heal", "Defender": "Shield", "Commander": "Buff"}.get(creature["class"])
        if role_effect is not None:
            require(effect == role_effect,
                    f"{cid}: {creature['class']} role requires {role_effect}, got {effect}")
        require(effect in {"Damage", "Heal", "Shield", "Buff", "ApplyBurn", "Freeze", "Stun"},
                f"{cid}: unsupported signature skill effect {effect}")
        expected_target = {
            "Damage": "EnemySingle", "ApplyBurn": "EnemySingle",
            "Freeze": "EnemySingle", "Stun": "EnemySingle",
            "Heal": "AllyLowestHpRatio", "Shield": "SelfOrAlly", "Buff": "SelfOrAlly",
        }[effect]
        require(target_rule == expected_target,
                f"{cid}: {effect} must target {expected_target}, got {target_rule}")
        power = skill.get("power")
        require(type(power) in (int, float) and power >= 0, f"{cid}: invalid skill power")
        cooldown = skill.get("cooldownTurns")
        require(type(cooldown) is int and cooldown >= 0, f"{cid}: invalid cooldownTurns")
        duration = skill.get("durationTurns", 0)
        secondary = skill.get("secondaryPower", 0)
        chain = skill.get("chainToNextEnemy", False)
        chain_ratio = skill.get("chainDamageRatio", 0.5)
        require(type(duration) is int and duration >= 0, f"{cid}: invalid durationTurns")
        require(type(secondary) is int and secondary >= 0, f"{cid}: invalid secondaryPower")
        require(type(chain) is bool, f"{cid}: chainToNextEnemy must be boolean")
        require(type(chain_ratio) in (int, float) and 0 <= chain_ratio <= 1,
                f"{cid}: chainDamageRatio must be between 0 and 1")
        if effect == "ApplyBurn":
            require(duration >= 1 and secondary >= 1, f"{cid}: ApplyBurn needs durationTurns and secondaryPower")
        if effect in {"Freeze", "Stun"}:
            require(duration >= 1, f"{cid}: {effect} needs durationTurns")
        if chain:
            require(effect == "Stun" and chain_ratio > 0,
                    f"{cid}: chain target is only supported for Stun with a positive ratio")

    batch = data.get("batchSummary", {})
    require(batch.get("count") == len(creatures), "batchSummary.count does not match records")
    require(batch.get("uniqueIds") == len(creature_ids), "batchSummary.uniqueIds mismatch")
    declared_counts = batch.get("rarityCounts", {})
    actual_counts = {rarity: counts.get(rarity, 0) for rarity in RARITY_CODES}
    require(declared_counts == actual_counts,
            f"batchSummary rarity counts mismatch: declared={declared_counts}, actual={actual_counts}")
    return len(creatures)


def validate_odds(data: dict) -> int:
    require(data.get("schemaVersion") == 1, "Unsupported summon odds schemaVersion")
    require(data.get("configId") == "GLIKA_SUMMON_BASIC_SCROLL_ODDS", "Unexpected odds configId")
    require(data.get("basis") == "basis-points", "Odds basis must be basis-points")
    total = data.get("probabilityTotal")
    require(type(total) is int and total == 10000, "probabilityTotal must equal 10000 basis points")
    scrolls = data.get("scrolls")
    require(isinstance(scrolls, list) and scrolls, "scrolls must be a non-empty array")
    scroll_ids: set[str] = set()
    for scroll in scrolls:
        require(isinstance(scroll, dict), "Each scroll must be an object")
        sid = scroll.get("id")
        require(isinstance(sid, str) and sid.strip(), "Scroll is missing ID")
        require(sid not in scroll_ids, f"Duplicate scroll ID: {sid}")
        scroll_ids.add(sid)
        weights = scroll.get("rarityWeights")
        require(isinstance(weights, dict), f"{sid}: rarityWeights must be an object")
        require(set(weights) == set(RARITY_CODES), f"{sid}: rarity keys must cover all five rarities")
        for rarity, weight in weights.items():
            require(type(weight) is int and weight >= 0,
                    f"{sid}: {rarity} weight must be a non-negative integer")
        require(sum(weights.values()) == total,
                f"{sid}: rarity weights sum to {sum(weights.values())}, expected {total}")
    return len(scrolls)



def validate_basic_roll_boundaries(weights: dict) -> None:
    """Verify every inclusive/exclusive probability boundary deterministically."""
    boundaries = []
    cursor = 0
    expected = []
    for rarity in ("Common", "Uncommon", "Rare", "Epic", "Legendary"):
        weight = weights[rarity]
        if weight > 0:
            expected.append((cursor, rarity))
            expected.append((cursor + weight - 1, rarity))
        cursor += weight
    require(cursor == 10000, "Basic scroll boundary test requires 10000 total weights")
    for roll, expected_rarity in expected:
        cursor = 0
        actual = None
        for rarity in ("Common", "Uncommon", "Rare", "Epic", "Legendary"):
            cursor += weights[rarity]
            if roll < cursor:
                actual = rarity
                break
        require(actual == expected_rarity,
                f"Basic scroll boundary mismatch at roll {roll}: {actual} != {expected_rarity}")



def validate_basic_summon_transaction(runtime_source: str) -> None:
    """Validate the shared inventory -> roll -> consume -> commit -> refund transaction."""
    start = runtime_source.find("public static bool TryClaimScrollReward")
    require(start >= 0, "Generic summon claim method is missing")
    end = runtime_source.find("private static SummonResult BuildResult", start)
    require(end > start, "Generic summon claim method boundary is missing")
    method = runtime_source[start:end]
    required = (
        'CampaignProgress.GetInventoryQuantity(scrollId + "_SUMMON_SCROLL") <= 0',
        "TrySummonScroll(scrollId, out SummonResult rolled, out error)",
        "CampaignProgress.TryConsumeSummonScroll(scrollId)",
        "CampaignProgress.TryGrantSummonReward(rolled.CreatureId, rolled.Rarity, rolled.RewardId)",
        "CampaignProgress.GrantSummonScroll(scrollId, 1)",
    )
    positions = [method.find(token) for token in required]
    require(all(position >= 0 for position in positions),
            "Summon transaction is missing inventory/roll/consume/commit/refund guard")
    require(positions == sorted(positions),
            "Summon transaction order must be check -> roll -> consume -> commit -> refund")
    for scroll_id in ("BASIC", "RARE", "LEGENDARY"):
        require(f'TryClaim{scroll_id.title()}SummonReward' in runtime_source,
                f"{scroll_id} summon claim wrapper is missing")
        require(f'TrySummon{scroll_id.title()}' in runtime_source,
                f"{scroll_id} summon roll wrapper is missing")


def validate_battle_roster_and_skills(catalog: dict, runtime_source: str) -> None:
    """Check every catalog fighter at the roster-to-battle boundary."""
    expected_targets = {"Damage": "EnemySingle", "ApplyBurn": "EnemySingle",
                        "Freeze": "EnemySingle", "Stun": "EnemySingle",
                        "Heal": "AllyLowestHpRatio", "Shield": "SelfOrAlly",
                        "Buff": "SelfOrAlly"}
    creatures = catalog.get("creatures", [])
    require(bool(creatures), "Battle roster cannot be validated against an empty catalog")
    for creature in creatures:
        creature_id = creature.get("id", "<unknown>")
        stats = creature.get("stats") or {}
        for stat in ("hp", "attack", "defense", "speed"):
            value = stats.get(stat)
            require(isinstance(value, int) and not isinstance(value, bool) and value > 0,
                    f"{creature_id}: battle stat {stat} must be a positive integer")
        skill = creature.get("signatureSkill") or {}
        effect = skill.get("effect")
        require(effect in expected_targets, f"{creature_id}: unsupported battle skill effect {effect!r}")
        require(skill.get("targetRule") == expected_targets[effect],
                f"{creature_id}: {effect} must target {expected_targets[effect]}")
        power = skill.get("power")
        require(isinstance(power, (int, float)) and not isinstance(power, bool) and power > 0,
                f"{creature_id}: skill power must be positive")
        cooldown = skill.get("cooldownTurns")
        require(isinstance(cooldown, int) and not isinstance(cooldown, bool) and cooldown >= 1,
                f"{creature_id}: skill cooldown must be at least one turn")
        duration = skill.get("durationTurns", 0)
        secondary = skill.get("secondaryPower", 0)
        chain = skill.get("chainToNextEnemy", False)
        chain_ratio = skill.get("chainDamageRatio", 0.5)
        require(isinstance(duration, int) and not isinstance(duration, bool) and duration >= 0,
                f"{creature_id}: invalid durationTurns")
        require(isinstance(secondary, int) and not isinstance(secondary, bool) and secondary >= 0,
                f"{creature_id}: invalid secondaryPower")
        require(isinstance(chain, bool), f"{creature_id}: chainToNextEnemy must be boolean")
        require(isinstance(chain_ratio, (int, float)) and not isinstance(chain_ratio, bool) and 0 <= chain_ratio <= 1,
                f"{creature_id}: chainDamageRatio must be between 0 and 1")
        if effect == "ApplyBurn":
            require(duration >= 1 and secondary >= 1, f"{creature_id}: ApplyBurn needs duration and secondary damage")
        if effect in {"Freeze", "Stun"}:
            require(duration >= 1, f"{creature_id}: {effect} needs duration")
        if chain:
            require(effect == "Stun" and chain_ratio > 0, f"{creature_id}: chain is only valid for Stun")
        require(bool(skill.get("name")), f"{creature_id}: signature skill name is missing")
    for required in (
        "var owned = CollectionRosterService.GetAll();",
        "var squadSlots = SquadRosterService.GetSlots();",
        "owned.FirstOrDefault(x => x.InstanceId == instanceId)",
        "SummonService.TryGetCreatureStats(instance.CreatureId",
        "CollectionRosterService.GetStarStatMultiplier(instanceId)",
        "starMultiplier",
        "SummonService.TryGetCreatureSkillData(instance.CreatureId",
        "out int skillDuration, out int skillSecondaryPower, out bool skillChain, out float skillChainRatio",
        "SkillDurationTurns", "SkillSecondaryPower", "SkillChainToNextEnemy", "SkillChainDamageRatio",
        "new CreatureSpec(name, element.ToUpperInvariant(), hp, attack, defense, speed",
        "instance.Level",
        "allies.Add(CreateCombatant(spec, true, allyIndex++));",
        "private bool ApplyCatalogSignatureSkill(Combatant caster, Combatant selected)",
        'if(effect=="heal")', 'if(effect=="shield")', 'if(effect=="buff")',
        'effect!="applyburn"', 'effect!="freeze"', 'effect!="stun"',
        'effect=="applyburn"', 'effect=="freeze"', 'effect=="stun"',
        "ApplyPlayerControl(enemyTarget,true,durationTurns)",
        "ApplyPlayerControl(enemyTarget,false,durationTurns)",
        "int appliedDuration = Mathf.Max(1, duration);",
        "appliedDuration + durationLabel",
        "DealDamage(caster,enemyTarget,damage",
        "ExecuteCatalogAbility(active, target)",
        "AbilityState.CooldownRemaining",
        "CreatureId=spec.CreatureId",
        "instance.CreatureId, instance.InstanceId, creatureDefinition",
        "string[] partyIds = allies.Select(x => string.IsNullOrEmpty(x.CreatureId) ? x.Name : x.CreatureId).ToArray();",
        "CampaignProgress.GetCreatureHealthPermille(spec.CreatureId ?? spec.Name)",
        "CollectionRosterService.GetHealthPermille(spec.InstanceId)",
        "CollectionRosterService.SaveSquadHealth(",
        "CampaignProgress.GetEquippedEquipment(spec.CreatureId ?? spec.Name)",
        "catalog creature health IDs",
    ):
        require(required in runtime_source, f"Battle roster/skill integration is missing {required!r}")
    require(r'public string Name, Element, CreatureId, InstanceId, SkillName, SkillEffect, SkillTargetRule;\n            public SkillDefinition SignatureSkill;' in runtime_source and
            "public int SkillCooldownTurns, SkillDurationTurns, SkillSecondaryPower, BuffTurns, BuffAttackBonus;" in runtime_source and
            "public bool SkillChainToNextEnemy;" in runtime_source and
            "public CreatureDefinition Definition;" in runtime_source,
            "The generator does not inject all signature-skill runtime fields into Combatant")
    require("CreatureId=spec.CreatureId,InstanceId=spec.InstanceId,SkillName=spec.SkillName" in runtime_source and
            "SkillDurationTurns=spec.SkillDurationTurns" in runtime_source and
            "SkillChainToNextEnemy=spec.SkillChainToNextEnemy" in runtime_source and
            "Definition=spec.Definition" in runtime_source,
            "The generator does not initialize Combatant from the complete CreatureSpec skill data")
    require("SummonedElementColor(element)" in runtime_source,
            "Summoned fighter element is not transferred to the battle visual spec")
    require("if (allyIndex == 0 && !hasAssignedSquad)" in runtime_source,
            "Legacy starter roster fallback is missing when no custom squad is assigned")
    require("OrderBy(x=>(float)x.Hp/x.MaxHp)" in runtime_source,
            "Heal must select the living ally with the lowest HP ratio")
    require('targetRule=="SelfOrAlly"' in runtime_source,
            "Shield/Buff must not apply to enemy targets")
    require("Ally Target Marker" in runtime_source and "Enemy Target Marker" in runtime_source,
            "Ally and enemy target rings must have distinct visual identities")
    require("targetMarkers.TryGetValue(selectedTarget,out var marker))marker.SetActive(true);" in runtime_source,
            "Selecting an ally must activate its target ring")


def validate_graphics_pipeline() -> None:
    """Check that the owner-provided creature, menu and combat-FX art is wired into the patch chain."""
    menu_assets = (
        "backdrop.jpg", "arena_emerald.jpg", "arena_deepwood.jpg",
        "arena_frozen.jpg", "arena_fire.jpg", "arena_void.jpg",
        "EMERALD_CLOAK.jpg", "IGNIS_SIGIL.jpg", "MATRIX_CORE.jpg",
        "TITAN_PLATE.jpg", "VOLT_TALISMAN.jpg",
    )
    fx_assets = (
        "bolt.png", "burst.png", "flame.png", "glow.png", "leaf.png",
        "ring.png", "shard.png", "shield.png", "slash.png", "spark.png",
    )
    for asset in menu_assets:
        require((ROOT / "MenuArt" / asset).is_file(), f"Missing menu/arena artwork: {asset}")
    for asset in fx_assets:
        require((ROOT / "FxArt" / asset).is_file(), f"Missing combat FX artwork: {asset}")
    require(len(list((ROOT / "MenuArt").glob("*.jpg"))) == 11,
            "MenuArt must contain the 11 authored menu, arena and shop images")
    require(not (ROOT / "Art" / "OriginalFantasy").exists(),
            "Old fantasy creature archive must not remain in the playable Art folder")
    require(not (ROOT / "MenuArt" / "OriginalFantasy").exists(),
            "Old fantasy menu archive must not remain in the playable MenuArt folder")
    unity_creatures = ROOT.parent / "GLIKA-SUMMONERS-UNITY" / "Assets/_Project/Resources/Creatures"
    unity_menu = ROOT.parent / "GLIKA-SUMMONERS-UNITY" / "Assets/_Project/Resources/Menu"
    if unity_creatures.is_dir():
        require(not (unity_creatures / "OriginalFantasy").exists(),
                "Unity creature Resources must not contain the old fantasy archive")
        for picture in (ROOT / "Art").glob("*.png"):
            installed = unity_creatures / picture.name
            require(installed.is_file() and installed.read_bytes() == picture.read_bytes(),
                    f"Unity creature art is not the current Matrix picture: {picture.name}")
    if unity_menu.is_dir():
        require(not (unity_menu / "OriginalFantasy").exists(),
                "Unity menu Resources must not contain the old fantasy archive")
        for picture in (ROOT / "MenuArt").glob("*.jpg"):
            installed = unity_menu / picture.name
            require(installed.is_file() and installed.read_bytes() == picture.read_bytes(),
                    f"Unity menu art is not the current Matrix picture: {picture.name}")
    require(len(list((ROOT / "FxArt").glob("*.png"))) == 10,
            "FxArt must contain the 10 authored combat effect textures")
    for asset in fx_assets:
        data = (ROOT / "FxArt" / asset).read_bytes()
        width = int.from_bytes(data[16:20], "big")
        height = int.from_bytes(data[20:24], "big")
        require(width >= 512 and height >= 512, f"Combat FX artwork is too small: {asset} {width}x{height}")

    creature_patch = (ROOT / "ApplyCreatureArt.py").read_text(encoding="utf-8")
    menu_patch = (ROOT / "ApplyMenuArt.py").read_text(encoding="utf-8")
    ui_patch = (ROOT / "ApplyUiRedesign.py").read_text(encoding="utf-8")
    require("textureCompression: 0" in ui_patch and "alphaIsTransparency: 1" in ui_patch,
            "Combat FX textures must stay uncompressed with proper alpha")
    for required in (
        'ART.glob("*.png")', 'Resources/Creatures',
        "Sprite.Create(", "renderer.flipX = enemy",
        "GuardianBillboard", "GuardianProceduralAnimator",
    ):
        require(required in creature_patch, f"Creature artwork integration is missing {required!r}")
    for required in ('ART.glob("*.jpg")', "expected 11 pictures", 'Resources/Menu'):
        require(required in menu_patch, f"Menu artwork integration is missing {required!r}")
    for required in (
        'GlikaUi.cs', 'BattlePrototype.Ui.cs', 'GlikaFx.cs',
        'BattlePrototype.Fx.cs', 'FxArt', 'Resources/Fx',
    ):
        require(required in ui_patch, f"GLIKA UI/FX integration is missing {required!r}")

    shared_ui = (ROOT / "Redesign" / "GlikaUi.cs").read_text(encoding="utf-8")
    battle_ui = (ROOT / "Redesign" / "BattlePrototype.Ui.cs").read_text(encoding="utf-8")
    fx_source = (ROOT / "Redesign" / "GlikaFx.cs").read_text(encoding="utf-8")
    for required in ("Green", "Mint", "Dark", "Bright", "Glass", "Box(", "Style("):
        require(required in shared_ui, f"GLIKA Matrix UI palette/component is missing {required!r}")
    for required in ("LayoutUi()", "UpdateUi()", "UpdateTurnOrderUi()",
                     "GlikaRussianLocalization.Translate("):
        require(required in battle_ui, f"Battle UI integration is missing {required!r}")
    require('Resources.Load<Texture2D>("Fx/" + art)' in fx_source and "Sprite.Create(" in fx_source,
            "Combat effects are not loading the authored FX textures")


def main() -> int:
    try:
        catalog = load_json(CATALOG_PATH)
        odds = load_json(ODDS_PATH)
        creature_count = validate_catalog(catalog)
        validate_graphics_pipeline()
        scroll_count = validate_odds(odds)
        basic = next((item for item in odds["scrolls"] if item.get("id") == "BASIC"), None)
        require(basic is not None, "Basic scroll config (BASIC) is missing")
        validate_basic_roll_boundaries(basic["rarityWeights"])
        present_rarities = {item["rarity"] for item in catalog["creatures"]}
        require(present_rarities == set(RARITY_CODES),
                "Current partial catalog must contain at least one creature for each rarity")
        runtime_generator = ROOT / "ApplySummoningSystem.py"
        require(runtime_generator.is_file(), "Summon runtime generator is missing")
        runtime_source = runtime_generator.read_text(encoding="utf-8")
        validate_battle_roster_and_skills(catalog, runtime_source)
        validate_basic_summon_transaction(runtime_source)
        for required in (
            "TrySummonBasic", "TryResolveBasicRoll", "TryClaimStarterRare",
            "TryClaimBasicSummonReward", "BuildResult", "ResolveRarity",
            "Random.Range", "CampaignProgress.TryGrantStarterRare",
            "CampaignProgress.TryGrantSummonReward", "StarterRareRewardClaimed"
        ):
            require(required in runtime_source, f"Summon runtime is missing {required}")
        for required in (
            "SaveVersion = 4", "OwnedCreatureData", "OwnedCreatures",
            "TryGrantStarterRare", "TryGrantSummonReward", "GetOwnedCreatureIds",
            "CollectionRosterService", "CollectionCreatureInstance", "SquadSlots"
        ):
            require(required in runtime_source, f"Collection save migration is missing {required}")
        for required in (
            "BattlePrototype.cs", "STARTER REWARD:", "TryClaimStarterRare",
            "already been claimed", "rarity == \"Rare\"", "rarity == \"Epic\"",
            "rarity == \"Legendary\""
        ):
            require(required in runtime_source, f"Guaranteed starter flow is missing {required}")

        collection_module = ROOT / "Collection" / "CollectionRosterService.cs"
        squad_module = ROOT / "Squad" / "SquadRosterService.cs"
        ui_module = ROOT / "UI" / "CollectionRosterPanel.cs"
        for module in (collection_module, squad_module, ui_module):
            require(module.is_file(), f"Missing modular runtime source: {module}")
        collection_source = collection_module.read_text(encoding="utf-8")
        squad_source = squad_module.read_text(encoding="utf-8")
        ui_source = ui_module.read_text(encoding="utf-8")
        require("assigned.All(id => data.Creatures.Any(creature" in collection_source,
                "Collection squad validation must reject missing owned instances")
        require("slots.Any(id => !string.IsNullOrEmpty(id) && !ownedIds.Contains(id))" in squad_source,
                "Squad validation must reject missing owned instances")
        for required in (
            "InstanceId", "ClaimedRewardIds", "LegacyCampaignImported", "Shards",
            "GetFiltered", "duplicatesOnly", "newOnly", "CollectionSort.Level",
            "CollectionSort.Power", "ImportLegacyCampaignCollection", ".bak", "GetViewSettings", "SetViewSettings",
            "SetFavorite", "MarkViewed", "SetSquadSlot", "SwapSquadSlots", "GrantExperience", "GrantSquadExperience", "GetExperienceToNextLevel"
        ):
            require(required in collection_source, f"Collection module is missing {required}")
        for required in ("AssignToFirstEmpty", "Remove", "Swap", "Validate", "Capacity"):
            require(required in squad_source, f"Squad module is missing {required}")
        for required in (
            "GetCreatureCardSummary", "CycleRarity", "CycleClass", "CycleSort",
            "ToggleFavorites", "ToggleNew", "ToggleDuplicates", "AddSelected",
            "OnSquadSlot", "FAVORITE / UNFAVORITE", "DESELECT / CLEAR SLOT",
            "BASIC", "RARE", "LEGEND", "SummonBasic", "SummonRare", "SummonLegendary",
            "SummonWithScroll", "TryClaimScrollReward", 'scrollId + "_SUMMON_SCROLL"', "BASIC_SUMMON_SCROLL",
            "НОВОЕ СУЩЕСТВО!", "basicSummonButton.interactable",
            "rareSummonButton.interactable", "legendarySummonButton.interactable"
        ):
            require(required in ui_source, f"Collection UI is missing {required}")
        for required in (
            "CollectionRosterPanel", "rosterPanel.Initialize", "SquadRosterService.GetSlots",
            "TryGetCreatureStats", "TryGetCreatureSkillData", "ApplyCatalogSignatureSkill", "SkillEffect",
            "SummonedElementColor", "CollectionRosterService.StarterRewardClaimed", "GrantSquadExperience", "SkillCooldownTurns",
            "TryConsumeBasicSummonScroll", "GrantBasicSummonScroll", "BASIC_SUMMON_SCROLL"
        ):
            require(required in runtime_source, f"Runtime integration is missing {required}")

        # The approved first 18 roster and element assignment from the game plan.
        starter_elements = {
            "Asha": "Fire", "Seli": "Fire", "Serah": "Fire", "Zerik": "Fire", "Ketta": "Fire",
            "Lysette": "Water", "Orrin": "Water", "Pella": "Water", "Rusk": "Water",
            "Dorn": "Earth", "Mira": "Earth", "Mosskin": "Earth", "Thornak": "Earth", "Toma": "Earth",
            "Tarin": "Air", "Vey": "Air", "Nox": "Air", "Fenra": "Air",
        }
        by_name = {creature["name"]: creature for creature in catalog["creatures"]}
        for name, element in starter_elements.items():
            require(name in by_name, f"Approved starter roster creature is missing: {name}")
            require(by_name[name]["element"] == element,
                    f"{name}: expected starter element {element}, got {by_name[name]['element']}")
        starter_counts = {element: sum(1 for value in starter_elements.values() if value == element)
                          for element in ("Fire", "Water", "Earth", "Air")}
        require(starter_counts == {"Fire": 5, "Water": 4, "Earth": 5, "Air": 4},
                f"Starter element distribution is invalid: {starter_counts}")

        # Save migration and stable per-instance ownership contract.
        for required in (
            "SaveVersion = 2;",
            'Read(path) ?? Read(path + ".bak")',
            "(loaded.SaveVersion != 1 && loaded.SaveVersion != 2)",
            "data.SaveVersion = 2;",
            "seenInstances.Add(x.InstanceId)",
            "used.Add(data.SquadSlots[i])",
            "LegacyCampaignImported",
            'Guid.NewGuid().ToString("N")',
            "File.WriteAllText(temp,",
            "File.Copy(path, backup, true)",
            "File.Replace(temp, path, null)",
            "CollectionRosterService.GetHealthPermille(spec.InstanceId)",
            "CollectionRosterService.SaveSquadHealth(",
            "CreatureId=spec.CreatureId,InstanceId=spec.InstanceId",
            "allies.Select(x => x.InstanceId).ToArray()",
        ):
            require(required in collection_source + runtime_source,
                    f"Collection save/instance ownership contract is missing {required!r}")

        # Campaign save migrations must form a forward-only v3 -> v4 -> v5 -> v6 chain.
        rune_generator = ROOT / "ApplyRuneSystem.py"
        require(rune_generator.is_file(), "Rune save migration generator is missing")
        rune_source = rune_generator.read_text(encoding="utf-8")
        for required in (
            "loaded.SaveVersion == 4", "loaded.SaveVersion = 5",
            "loaded.SaveVersion == 5", "loaded.SaveVersion = 6",
            "loaded.SaveVersion != 6",
        ):
            require(required in rune_source,
                    f"Campaign v4-v6 migration contract is missing {required!r}")
        for required in (
            "loaded.SaveVersion == 3", "loaded.SaveVersion = 4",
            "loaded.SaveVersion != 4",
        ):
            require(required in runtime_source,
                    f"Campaign v3-v4 migration contract is missing {required!r}")
    except ValidationError as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1
    print(
        f"PASS: catalog records={creature_count}; "
        f"unique creature/skill IDs; enums and positive stats valid; "
        f"target roster=1000; scroll configs={scroll_count}; odds sum=10000 bp; "
        f"basic scroll probability boundaries passed."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
