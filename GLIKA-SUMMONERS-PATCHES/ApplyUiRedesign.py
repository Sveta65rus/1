#!/usr/bin/env python3
"""New layout of the menu, battle bar, shop and hero screen (Redesign/*.cs).

Runs at the end of ApplyMenuArt.py, after every patch that edits the old screens.
"""
import shutil
from pathlib import Path

ROOT = Path("GLIKA-SUMMONERS-UNITY/Assets/_Project/Scripts")
SOURCE = Path(__file__).resolve().parent / "Redesign"

shutil.copyfile(SOURCE / "GlikaUi.cs", ROOT / "UI/GlikaUi.cs")
shutil.copyfile(SOURCE / "BattlePrototype.Ui.cs", ROOT / "Battle/BattlePrototype.Ui.cs")
shutil.copyfile(SOURCE / "CollectionRosterPanel.cs", ROOT / "Summoning/CollectionRosterPanel.cs")

path = ROOT / "Battle/BattlePrototype.cs"
text = path.read_text(encoding="utf-8")


def replace(old, new, label):
    global text
    if text.count(old) != 1:
        raise SystemExit(f"UiRedesign: expected exactly one anchor for {label}, found {text.count(old)}")
    text = text.replace(old, new, 1)


replace("public sealed class BattlePrototype : MonoBehaviour", "public sealed partial class BattlePrototype : MonoBehaviour", "class")
replace("BuildArena(); BuildCamera(); BuildHud();", "BuildArena(); BuildCamera(); BuildHud(); LayoutUi();", "layout")
replace("            UpdateBackdrop();\n", "            UpdateBackdrop();\n            UpdateUi();\n", "update")
start = text.find("        private void RefreshShopButtons()")
end = text.find("        private void ChangeSelectedStage(", start)
if start < 0 or end < 0:
    raise SystemExit("UiRedesign: old shop method not found")
text = text[:start] + text[end:]
path.write_text(text, encoding="utf-8")
print("Installed the new menu, battle, shop and hero screens.")
