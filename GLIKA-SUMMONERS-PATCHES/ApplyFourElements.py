"""Four elements: fire > air > earth > water > fire. Former nature -> earth, ice -> water, electric -> air."""
from pathlib import Path
import re

ASSETS = Path("GLIKA-SUMMONERS-UNITY/Assets")


def edit(relative, changes):
    path = ASSETS / relative
    text = path.read_text(encoding="utf-8")
    for pattern, new, expected in changes:
        text, count = re.subn(pattern, new, text)
        if count != expected:
            raise SystemExit("Four elements patch: %s expected %d, found %d: %s" % (relative, expected, count, pattern))
    path.write_text(text, encoding="utf-8")


edit("_Project/Scripts/Creatures/CreatureDefinition.cs", [
    (r"enum CreatureElement \{[^}]*\}", "enum CreatureElement { Fire, Water, Earth, Air }", 1)])

edit("Editor/GlikaSummonersAssetFactory.cs", [
    (r"CreatureElement\.Nature\b", "CreatureElement.Earth", 1),
    (r"CreatureElement\.Ice\b", "CreatureElement.Water", 1),
    (r"CreatureElement\.Electric\b", "CreatureElement.Air", 1)])

edit("_Project/Scripts/UI/GlikaRussianLocalization.cs", [
    (r'[ \t]*\["NATURE"\]="ПРИРОДА",\r?\n', "", 1),
    (r'\["ICE"\]="ЛЁД"', '["WATER"]="ВОДА"', 1),
    (r'\["ELECTRIC"\]="ЭЛЕКТРИЧЕСТВО"', '["AIR"]="ВОЗДУХ"', 1)])

CHART = '''case "FIRE": return targetElement == "AIR" ? 1.35f : targetElement == "WATER" ? .85f : 1f;
                case "AIR": return targetElement == "EARTH" ? 1.35f : targetElement == "FIRE" ? .85f : 1f;
                case "EARTH": return targetElement == "WATER" ? 1.35f : targetElement == "AIR" ? .85f : 1f;
                case "WATER": return targetElement == "FIRE" ? 1.35f : targetElement == "EARTH" ? .85f : 1f;'''

edit("_Project/Scripts/Battle/BattlePrototype.cs", [
    # advantage chart
    (r'// Five-element cycle:[^\n]*', '// Four-element cycle: FIRE > AIR > EARTH > WATER > FIRE.', 1),
    (r'case "FIRE": return targetElement[^\n]*\n(?:[ \t]*case "[A-Z]+": return targetElement[^\n]*\n){4}', CHART + "\n", 1),
    # colour tables: earth already has its own case, so the nature one goes away
    (r'[ \t]*case "NATURE": return new Color\([^\n]*\n', "", 2),
    (r'"NATURE"', '"EARTH"', 3),
    (r'"ICE"', '"WATER"', 4),
    (r'"ELECTRIC"', '"AIR"', 4),
])
print("Installed four elements.")
