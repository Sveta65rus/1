#!/usr/bin/env python3
"""Install the modular ability/passive runtime into the disposable Unity copy."""
from pathlib import Path
import shutil

PATCH = Path(__file__).resolve().parent
PROJECT = PATCH.parent / "GLIKA-SUMMONERS-UNITY"
SOURCE = PATCH / "Abilities"
DEST = PROJECT / "Assets/_Project/Scripts/Abilities"
FILES = ("AbilityContract.cs", "AbilityRuntime.cs", "PassiveEventBus.cs")

if not PROJECT.is_dir():
    raise SystemExit("ApplyAbilitySystem: disposable Unity project copy is missing")
DEST.mkdir(parents=True, exist_ok=True)
for name in FILES:
    source = SOURCE / name
    if not source.is_file():
        raise SystemExit("ApplyAbilitySystem: missing template " + str(source))
    shutil.copyfile(source, DEST / name)

for name, markers in {
    "AbilityContract.cs": ("FromLegacySignatureSkill", "AbilityDefinition", "PassiveDefinition"),
    "AbilityRuntime.cs": ("AbilityExecutor", "TryReserve", "CommitReservation", "CancelReservation"),
    "PassiveEventBus.cs": ("PassiveEventBus", "Publish", "PassiveRuntimeState"),
}.items():
    content = (DEST / name).read_text(encoding="utf-8")
    missing = [marker for marker in markers if marker not in content]
    if missing:
        raise SystemExit(name + ": missing contract markers: " + ", ".join(missing))

print("Installed ability/passive contracts into disposable Unity copy.")
