#!/usr/bin/env python3
"""Install the modular ability/passive runtime into the disposable Unity copy."""
from pathlib import Path
import shutil
import json
from migrate_ability_catalog import migrate_catalog

PATCH = Path(__file__).resolve().parent
PROJECT = PATCH.parent / "GLIKA-SUMMONERS-UNITY"
SOURCE = PATCH / "Abilities"
DEST = PROJECT / "Assets/_Project/Scripts/Abilities"
FILES = ("AbilityContract.cs", "AbilityRuntime.cs", "PassiveEventBus.cs", "PassiveRuntimePolicies.cs")

if not PROJECT.is_dir():
    raise SystemExit("ApplyAbilitySystem: disposable Unity project copy is missing")
DEST.mkdir(parents=True, exist_ok=True)
for name in FILES:
    source = SOURCE / name
    if not source.is_file():
        raise SystemExit("ApplyAbilitySystem: missing template " + str(source))
    shutil.copyfile(source, DEST / name)

catalog_source = PATCH / "Data/CreatureCatalog.v1.json"
catalog_output = PROJECT / "Assets/Resources/GLIKA_AbilityCatalog.v2.json"
migrated_catalog = migrate_catalog(json.loads(catalog_source.read_text(encoding="utf-8")))
catalog_output.parent.mkdir(parents=True, exist_ok=True)
catalog_output.write_text(json.dumps(migrated_catalog, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

for name, markers in {
    "AbilityContract.cs": ("FromLegacySignatureSkill", "AbilityDefinition", "PassiveDefinition"),
    "AbilityRuntime.cs": ("AbilityExecutor", "TryReserve", "CommitReservation", "CancelReservation"),
    "PassiveEventBus.cs": ("PassiveEventBus", "Publish", "PassiveRuntimeState"),
}.items():
    content = (DEST / name).read_text(encoding="utf-8")
    missing = [marker for marker in markers if marker not in content]
    if missing:
        raise SystemExit(name + ": missing contract markers: " + ", ".join(missing))

assembly_definition = {
    "name": "GLIKA.Summoners.Abilities",
    "rootNamespace": "Glika.Summoners",
    "references": [],
    "includePlatforms": [],
    "excludePlatforms": [],
    "allowUnsafeCode": False,
    "overrideReferences": False,
    "precompiledReferences": [],
    "autoReferenced": True,
    "defineConstraints": [],
    "versionDefines": [],
    "noEngineReferences": False,
}
(DEST / "GLIKA.Summoners.Abilities.asmdef").write_text(
    json.dumps(assembly_definition, indent=2) + chr(10), encoding="utf-8"
)

print("Installed ability/passive contracts into disposable Unity copy.")
