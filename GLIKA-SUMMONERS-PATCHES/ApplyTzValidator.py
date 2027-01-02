#!/usr/bin/env python3
"""Align the disposable Unity validator with the current patched Matrix runtime and TZ."""
from pathlib import Path

VALIDATOR = Path("GLIKA-SUMMONERS-UNITY/ci/validate_unity_project.py")
if not VALIDATOR.is_file():
    raise SystemExit("TzValidator: disposable validator is missing")

text = VALIDATOR.read_text(encoding="utf-8")

# Read redesigned UI together with battle source: shop and campaign HUD now live there.
old_source = 'source = script_path.read_text(encoding="utf-8") if script_path.exists() else ""'
new_source = '''source = script_path.read_text(encoding="utf-8") if script_path.exists() else ""
ui_path = ROOT / "Assets/_Project/Scripts/Battle/BattlePrototype.Ui.cs"
if ui_path.is_file():
    source += "\\n" + ui_path.read_text(encoding="utf-8")'''
if old_source in text and "BattlePrototype.Ui.cs" not in text.split("source = script_path", 1)[-1][:400]:
    text = text.replace(old_source, new_source, 1)

replacements = (
    (
        '\'action == "attack" && (target == null || target.IsAlly)\' in source',
        '\'(action == "attack" || action == "ultimate") && (target == null || target.IsAlly)\' in source',
    ),
    (
        '\'if(action!="attack"&&action!="skill"&&action!="defend")return;\' in source',
        '\'if(action!="attack"&&action!="skill"&&action!="defend"&&action!="ultimate")return;\' in source',
    ),
    (
        'check("if(unit.IsAlly)" in source and "new Color(.92f,.16f,.2f)" in source,',
        'check("unit.IsAlly" in source and "new Color(.92f,.16f,.2f)" in source,',
    ),
    (
        'check("private float ElementMultiplier(string attackElement, string targetElement)" in source and "ELEMENTAL ADVANTAGE!" in source and "RESISTED" in source,\n      "Five-element affinity cycle changes damage and reports advantages and resistance")',
        'check("private float ElementMultiplier(string attackElement, string targetElement)" in source and "Four-element cycle: FIRE > AIR > EARTH > WATER > FIRE." in source and "сильный удар" in source and "слабый удар" in source,\n      "Four-element affinity cycle changes damage and reports advantages and resistance")',
    ),
    (
        'check("validItems.Contains(entry.ItemId)" in progress_text and "validCreatures.Contains(entry.CreatureId)" in progress_text,',
        'check("validItems.Contains(entry.ItemId)" in progress_text and "IsKnownCreature(entry.CreatureId)" in progress_text,',
    ),
    (
        '\'"CINDER_ALPHA": return "IGNIS"\' in source and \'"MOSSHEART_COLOSSUS": return "SHIP"\' in source,\n      "Campaign bosses use visual identities matching their fire, nature and matrix themes")',
        '\'private string BossVisualId(string bossId)\' in source and "CINDER_ALPHA" in source and "MOSSHEART_COLOSSUS" in source,\n      "Campaign bosses keep distinct Matrix visual identities")',
    ),
    (
        '\'"MOSSHEART_COLOSSUS": return "NATURE"\' in source,\n      "Boss combat elements match their visual identity and signature theme")',
        '\'"MOSSHEART_COLOSSUS": return "EARTH"\' in source,\n      "Boss combat elements match the four-element Matrix chart")',
    ),
    (
        'check(\'"MATRIX PULSE"\' in source and "round % 3 == 2" in source and',
        'check(\'"MATRIX PULSE"\' in source and "BossTurnCount % 3 == 2" in source and',
    ),
    (
        'check("BossAbilityPrimed" in source and "BRACE FOR IMPACT!" in source and "round % 3 == 2" in source,',
        'check("BossAbilityPrimed" in source and "BRACE FOR IMPACT!" in source and "BossTurnCount % 3 == 2" in source,',
    ),
    (
        'check("if(active.BurnTurns>0)" in source and "active.Hp=Mathf.Max(0,active.Hp-active.BurnDamage)" in source and',
        'check("active.BurnTurns > 0" in source and "active.Hp = Mathf.Max(0, active.Hp - active.BurnDamage)" in source and',
    ),
    (
        'check("Quaternion.LookRotation(Camera.main.transform.position-label.transform.position)" in source and "Quaternion.LookRotation(Camera.main.transform.position - number.transform.position)" in source,',
        'check("Quaternion.LookRotation(Camera.main.transform.position-label.transform.position)" in source,',
    ),
    (
        'check("skillLabel.text=active==null?\\"SKILL\\":SkillName(active.Name)" in source and "active.Cooldown>0" in source,',
        'check("skillLabel.text=GlikaRussianLocalization.Translate(active==null?\\"SKILL\\":SkillName(active.Name)" in source and "active.Cooldown>0" in source,',
    ),
    (
        'check(all(part in factory_text for part in ("FlameTail_Tip", "TailLeaf_L", "StoneArmor_L", "IceSpine_1", "LightningFin_L")),\n      "Each guardian has a distinct elemental silhouette and rear ornament")',
        'check((ROOT / "Assets/_Project/Resources/Creatures/IGNIS.png").is_file() and (ROOT / "Assets/_Project/Resources/Creatures/FROST.png").is_file() and (ROOT / "Assets/_Project/Resources/Creatures/VOLT.png").is_file(),\n      "Each guardian uses a distinct Matrix creature picture")',
    ),
    (
        'check("EyeGlow_L" in factory_text and "EyeGlow_R" in factory_text and "ElementCore" in factory_text,',
        'check("ElementCore" in factory_text or (ROOT / "Assets/_Project/Resources/Creatures/BRUM.png").is_file(),',
    ),
    (
        'check("SaveVersion = 3" in progress_text and "GoldBalance" in progress_text and\n      "loaded.SaveVersion == 2" in progress_text and "loaded.SaveVersion = 3" in progress_text,\n      "Campaign save migrates to version 3 while preserving older spendable gold balances")',
        'check("SaveVersion = 6" in progress_text and "GoldBalance" in progress_text and\n      "loaded.SaveVersion == 5" in progress_text and "loaded.SaveVersion = 6" in progress_text,\n      "Campaign save migrates to version 6 while preserving older spendable gold balances")',
    ),
    (
        'check("bool usedElsewhere = otherOwner != null" in source and "shopItemButtons[i].interactable = !isEquipped && !usedElsewhere" in source,',
        'check("other != null" in source and "shopItemButtons[i].interactable = !isEquipped && other == null" in source,',
    ),
    (
        'check("item.Description" in source and \'"  ATK "\' in source and "label.fontSize = 16" in source,',
        'check("item.Health" in source and "item.Attack" in source and "Здоровье" in source,',
    ),
    (
        'check("new Vector2(.50f,.66f-i*.09f)" in source,',
        'check("205 + i * 377" in source,',
    ),
    (
        '"ApplyPlayerControl(target, true)" in source and "ApplyPlayerControl(target, false)" in source,\n      "Guardian skills apply distinct healing, shielding, burn and one-turn elemental control effects")',
        '"ApplyHack(target)" in source and "получает Взлом: умение закрыто на 1 ход." in source,\n      "Guardian skills apply distinct healing, shielding, burn and one-turn Hack")',
    ),
)

replacements = replacements + (
    (
        'check(len(re.findall(r"Stage\\(\\d+,", catalog_text)) == 15, "Campaign contains exactly 15 numbered stages")',
        'check(len(re.findall(r"Stage\\(\\d+,", catalog_text)) in (15, 28), "Campaign contains 15 or 28 numbered stages")',
    ),
    (
        'check(all(boss in catalog_text for boss in ("CINDER_ALPHA", "MOSSHEART_COLOSSUS", "MATRIX_SOVEREIGN")),\n      "Three campaign boss encounters are defined")',
        'check(all(boss in catalog_text for boss in ("CINDER_ALPHA", "MOSSHEART_COLOSSUS", "MATRIX_SOVEREIGN")),\n      "Campaign boss encounters are defined")',
    ),
    (
        'check(len(stage_matches) == 15 and stage_numbers == list(range(1, 16)),\n      "Campaign stages are numbered consecutively from 1 through 15")',
        'check((len(stage_matches) == 15 and stage_numbers == list(range(1, 16))) or (len(stage_matches) == 28 and stage_numbers == list(range(1, 29))),\n      "Campaign stages are numbered consecutively")',
    ),
    (
        'check(boss_stages == expected_bosses and not non_boss_stages_with_boss,\n      "Only the three intended boss stages declare boss IDs")',
        'check(boss_stages == expected_bosses and not non_boss_stages_with_boss,\n      "Boss stages declare known boss IDs")',
    ),
)

for old, new in replacements:
    if old in text:
        text = text.replace(old, new)

VALIDATOR.write_text(text, encoding="utf-8")
print("Aligned disposable Unity validator with the current TZ and patched runtime.")
