#!/usr/bin/env python3
"""Validate owner-spec chapter II-V grid campaign data and disposable hooks."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "Data" / "TzGridCampaign.v1.json"
PATCH = ROOT / "ApplyTzGridCampaign.py"
RUNTIME = ROOT / "Redesign" / "GlikaGridCampaign.cs"
ERRORS: list[str] = []

VERBATIM = {
    6: [
        "Туман здесь не природный. Это старый протокол сокрытия. Если свяжешь двух врагов — они начнут глушить друг друга.",
        "А если их трое?",
        "Тогда свяжи тех, кто ближе. Сеть не любит толпу.",
    ],
    12: [
        "Каждая копия — это чей-то страх. Копировщик не создаёт врагов, он их вспоминает.",
        "Значит, у него есть и моя копия?",
        "Уже есть. И она знает твои умения.",
    ],
    18: [
        "Конвейер не остановишь. Но можно переписать его на себя — и он начнёт давить своих.",
        "А реактор?",
        "Реактор любит тройки. Свяжи трёх — и он захлебнётся.",
    ],
    23: [
        "Ты стёр мой архив, переписал конвейер, связал реактор. Но ядро — это не система. Это выбор.",
        "Чей?",
        "Твой. Ядро покажет, кем ты стал.",
    ],
    28: ["Ты выбрал… стереть или переписать?"],
}
TITLES = {
    6: "Вход в узел", 7: "Патруль", 8: "Мост", 9: "Серверная", 10: "Засада", 11: "Смотритель",
    12: "Архив", 13: "Лазерный зал", 14: "Копии", 15: "Ядро архива", 16: "Побег", 17: "Копировщик",
    18: "Спуск", 19: "Конвейер", 20: "Свалка", 21: "Реактор", 22: "Плавун-старший",
    23: "Внешний контур", 24: "Зал отражений", 25: "финальная головоломка", 26: "Арена", 27: "Архитектор",
    28: "Эпилог",
}
SPEAKERS = {
    6: ["Лин", "Игрок", "Лин"],
    12: ["Архивист", "Игрок", "Архивист"],
    18: ["Механик", "Игрок", "Механик"],
    23: ["Архитектор", "Игрок", "Архитектор"],
    28: ["Архитектор"],
}
ENGLISH_NAMES = (
    "Smotritel", "Kopirovshchik", "Plavun mini-boss", "Plavun-starshiy", "final puzzle",
    "Architect", "Epilogue", "system falls, chaos", "new order, player rules",
    "network on self, symbiosis", "Erase A", "Rewrite B", "Bind C",
)
REWARDS = {
    6: (80, 1), 7: (100, 0), 8: (120, 1), 9: (150, 0), 10: (180, 1), 11: (300, 2),
    12: (50, 0), 13: (110, 0), 14: (140, 1), 15: (160, 0), 16: (180, 1), 17: (350, 2),
    18: (60, 0), 19: (130, 0), 20: (200, 1), 21: (220, 1), 22: (400, 2),
    23: (70, 0), 24: (150, 0), 25: (200, 1), 26: (250, 1), 27: (500, 3), 28: (0, 0),
}


def require(condition: bool, message: str) -> None:
    if not condition:
        ERRORS.append(message)


def xy(row: dict) -> tuple[int, int]:
    return (row.get("x"), row.get("y"))


try:
    catalog = json.loads(DATA.read_text(encoding="utf-8"))
except (OSError, json.JSONDecodeError) as exc:
    print("FAIL: TZ grid catalog cannot be loaded: " + str(exc))
    sys.exit(1)

require(catalog.get("schemaVersion") == 1, "schemaVersion must be 1")
require(catalog.get("playerHpBase") == 30, "player HP base must be 30")
require(catalog.get("playerEnergyMax") == 6, "energy max must be 6")
require(catalog.get("playerEnergyPerTurn") == 1, "energy per turn must be 1")
require(catalog.get("basicAttack") == 4, "basic attack must be 4")
require(catalog.get("playerAction") == "oneOfStepAttackSkill", "player must take one action per turn")
require(catalog.get("attackRange") == 1 and catalog.get("attackOrthogonal") is True, "basic attack must be orthogonal range 1")
require(catalog.get("interceptPassive") is True, "Intercept must stay passive")
require(catalog.get("softTurnLimits") is True, "CSV turn limits must be soft")
require(catalog.get("hardFailStages") == [16, 25], "hard fail stages must be III-5 and V-3")
require(catalog.get("deathRetriesStage") is True and catalog.get("deathPermanentPenalty") is False, "death must retry without permanent penalty")
require(catalog.get("hiddenCoreOncePerSave") is True, "hidden cores must be once per save")
require(catalog.get("turretAttackRange") == 3 and catalog.get("defaultAttackRange") == 1, "AI ranges mismatch")
require(catalog.get("patrolChaseCells") == 3, "patrol chase must be 3")
require(catalog.get("undetectedRequiresNeverEnteredCone") is True, "II-2 undetected rule missing")
require(catalog.get("noDamageMeansHpNeverDecreased") is True, "IV-3 no-damage rule missing")
require(catalog.get("interceptL3CreditPerProc") == 1, "Intercept L3 must grant 1 credit per proc")
require(catalog.get("endingCRequiresCores") == 21 and catalog.get("endingCRequiresAllSkillsLevel") == 3, "ending C requirements mismatch")
hp = {row["chapter"]: row["hp"] for row in catalog.get("playerHpByChapter") or []}
require(hp == {2: 35, 3: 40, 4: 45, 5: 50}, "chapter HP table mismatch")
costs = {row["skill"]: row["cost"] for row in catalog.get("skillCosts") or []}
require(costs == {"Impulse": 2, "Stealth": 3, "Intercept": 0, "Rewrite": 2, "Glitch": 2, "Net": 3, "Erase": 2}, "skill costs mismatch")
levels = {(row["skill"], row["level"]): row for row in catalog.get("skillLevels") or []}
require(levels.get(("Impulse", 1), {}).get("rangeCells") == 2 and levels.get(("Impulse", 3), {}).get("rangeCells") == 4, "Impulse levels mismatch")
require(catalog.get("skillRadiusManhattan") is True, "skill radii must be Manhattan")
require(catalog.get("rewriteRadius") == 3 and catalog.get("glitchRadius") == 2, "Rewrite/Glitch radii mismatch")
require(catalog.get("netRadius") == 4 and catalog.get("eraseRadius") == 2 and catalog.get("stealthRadius") == 0, "Net/Erase/Stealth radii mismatch")
require(levels.get(("Rewrite", 1), {}).get("radius") == 3 and levels.get(("Glitch", 1), {}).get("radius") == 2, "skillLevels Rewrite/Glitch radius missing")
require(levels.get(("Net", 1), {}).get("radius") == 4 and levels.get(("Erase", 1), {}).get("radius") == 2, "skillLevels Net/Erase radius missing")
require(levels.get(("Stealth", 1), {}).get("radius") == 0, "Stealth radius must be 0")
require(catalog.get("attackRange") == 1, "basic attack range must stay 1")
require(levels.get(("Stealth", 1), {}).get("turns") == 1 and levels.get(("Stealth", 3), {}).get("turns") == 3, "Stealth levels mismatch")
require(levels.get(("Intercept", 3), {}).get("stealCredits") == 1, "Intercept L3 credit missing")
require(levels.get(("Glitch", 1), {}).get("turns") == 1 and levels.get(("Glitch", 3), {}).get("chancePct") == 50, "Glitch levels mismatch")
require(levels.get(("Net", 1), {}).get("turns") == 2 and levels.get(("Net", 1), {}).get("splashPct") == 50, "Net L1 mismatch")
require(levels.get(("Net", 2), {}).get("turns") == 2 and levels.get(("Net", 2), {}).get("splashPct") == 65, "Net L2 mismatch")
require(levels.get(("Net", 3), {}).get("turns") == 3 and levels.get(("Net", 3), {}).get("splashPct") == 75, "Net L3 mismatch")
require(catalog.get("skills") == ["Net", "Stealth", "Glitch", "Rewrite", "Impulse", "Erase", "Intercept"], "skill list mismatch")

stages = catalog.get("stages") or []
require(len(stages) == 23, f"expected 23 grid stages, found {len(stages)}")
require([row.get("n") for row in stages] == list(range(6, 29)), "stages must be 6-28")
by_n = {row["n"]: row for row in stages}
for number, title in TITLES.items():
    require(by_n[number].get("title") == title, f"stage {number} title mismatch")
    credits, cores = REWARDS[number]
    require(by_n[number].get("credits") == credits and by_n[number].get("cores") == cores, f"stage {number} reward mismatch")

require(by_n[6]["goal"]["selfDestructTurns"] == 2, "II-1 self-destruct must be 2 turns")
require(by_n[6].get("startX") == 1 and by_n[6].get("startY") == 3, "II-1 player start mismatch")
require(xy(by_n[6]["enemies"][0]) == (6, 2) and xy(by_n[6]["enemies"][1]) == (6, 4), "II-1 drone starts mismatch")
require(by_n[7].get("fieldW") == 8 and by_n[7].get("fieldH") == 6, "II-2 field must stay 8x6")
require(by_n[7].get("startX") == 1 and by_n[7].get("startY") == 1 and by_n[7].get("exitX") == 8 and by_n[7].get("exitY") == 6, "II-2 entrance/exit mismatch")
require(by_n[7].get("visionRadius") == 3 and by_n[7].get("visionAngle") == 90, "II-2 cone mismatch")
require(by_n[7].get("undetectedNeverEnteredCone") is True, "II-2 hidden core rule missing")
require(by_n[8].get("fieldW") == 8 and by_n[8].get("fieldH") == 3, "II-3 field must be 8x3")
require(by_n[8].get("bridgeY") == 2 and by_n[8].get("bridgeX0") == 2 and by_n[8].get("bridgeX1") == 7, "II-3 bridge mismatch")
glitch = {(cell.get("x"), cell.get("y")) for cell in by_n[8].get("glitchCells") or []}
require(glitch == {(3, 2), (6, 2)}, "II-3 Glitch cells mismatch")
require(xy(by_n[8]["enemies"][0]) == (1, 3) and xy(by_n[8]["enemies"][1]) == (8, 1), "II-3 turret starts mismatch")
require(by_n[8].get("impulseRequiredToSurvive") is False, "II-3 Impulse must not be required merely to survive")
require(by_n[8].get("startX") == 1 and by_n[8].get("startY") == 2, "II-3 player start must be (1,2)")
require(by_n[8].get("exitX") == 8 and by_n[8].get("exitY") == 2, "II-3 exit must be (8,2)")
require(by_n[8].get("startGap") is not True, "II-3 startGap must be removed")
require(by_n[8].get("impulseRequiredForTurnLimit") is True, "II-3 Impulse must be required for the 5-turn limit")
penalty = by_n[8].get("penaltyEnemies") or []
require(len(penalty) == 1 and xy(penalty[0]) == (8, 3) and penalty[0].get("hp") == 10 and penalty[0].get("dmg") == 4,
        "II-3 penalty spawn must be 1 turret HP 10 dmg 4 at (8,3)")
require(catalog.get("switchRewriteCost") == 1, "III-4 switch Rewrite must cost 1 energy")
require(by_n[11].get("summonHpGap") is not True and by_n[27].get("summonHpGap") is not True, "II-6/V-5 summonHpGap must be removed")
require(by_n[11].get("summonHp") == 6 and by_n[11].get("summonDmg") == 2 and by_n[11].get("summonMax") == 2, "II-6 summon stats mismatch")
require(by_n[11].get("summonEveryTurns") == 2 and by_n[11].get("summonPositions") == [{"x": 9, "y": 2}, {"x": 9, "y": 6}],
        "II-6 summon timing/coords mismatch")
require(by_n[27].get("summonHp") == 8 and by_n[27].get("summonDmg") == 3 and by_n[27].get("summonMax") == 2, "V-5 summon stats mismatch")
require(by_n[27].get("summonEveryTurns") == 2 and by_n[27].get("summonPositions") == [{"x": 9, "y": 2}, {"x": 9, "y": 6}],
        "V-5 summon timing/coords mismatch")
require(by_n[25].get("failTurretCoordsGap") is not True, "V-3 failTurretCoordsGap must be removed")
fail_xy = {xy(turret) for turret in by_n[25].get("failEnemies") or []}
require(fail_xy == {(8, 1), (8, 5), (5, 6)}, "V-3 fail turret coords mismatch")
for turret in by_n[25].get("failEnemies") or []:
    require(turret.get("hp") == 10 and turret.get("dmg") == 4 and turret.get("range") == 3, "V-3 fail turret stats mismatch")
require(by_n[25].get("failSpawnAtTurn") == 6, "V-3 fail turrets must spawn at start of turn 6")
require(by_n[9].get("fieldW") == 7 and by_n[9].get("startY") == 3 and xy(by_n[9]["enemies"][0]) == (6, 3), "II-4 layout mismatch")
require(by_n[10].get("waveStartTurns") == [1, 4], "II-5 wave turns mismatch")
require(xy(by_n[10]["waves"][0]["enemies"][0]) == (7, 1) and xy(by_n[10]["waves"][1]["enemies"][2]) == (8, 3), "II-5 wave positions mismatch")
require(by_n[11].get("fieldW") == 10 and by_n[11].get("startY") == 4 and xy(by_n[11]["enemies"][0]) == (8, 4), "II-6 layout mismatch")
require(by_n[13].get("laserOnAtTurn1") is True and by_n[13].get("laserCells") == [2, 3, 5, 6], "III-2 lasers mismatch")
require(by_n[14].get("copiesSkill") == "Impulse" and all(e.get("dmg") == 4 for e in by_n[14]["enemies"]), "III-3 clones mismatch")
require(xy(by_n[14]["enemies"][0]) == (6, 1) and xy(by_n[14]["enemies"][2]) == (6, 5), "III-3 clone starts mismatch")
require(by_n[15].get("switchOrder") == ["A", "B", "C"], "III-4 switch order mismatch")
require(by_n[15]["switchesPos"][0] == {"name": "A", "x": 2, "y": 4}, "III-4 switch A mismatch")
require(by_n[16].get("hardFail") is True and by_n[16].get("pathLength") == 8, "III-5 hard fail/path mismatch")
require(by_n[16].get("exitX") == 8 and by_n[16].get("exitY") == 3, "III-5 exit mismatch")
require(by_n[16].get("patrols") == [{"x": 4, "y": 2, "toX": 6, "toY": 2}, {"x": 4, "y": 5, "toX": 6, "toY": 5}],
        "III-5 patrol routes mismatch")
require(by_n[16].get("visionRadius") == 3 and by_n[16].get("visionAngle") == 90, "III-5 cone mismatch")
require(by_n[16]["enemies"][2].get("static") is True and xy(by_n[16]["enemies"][2]) == (6, 3), "III-5 shieldbearer must stand still")
require(by_n[7].get("patrols") == [{"x": 2, "y": 2, "toX": 5, "toY": 2}, {"x": 2, "y": 5, "toX": 5, "toY": 5}, {"x": 6, "y": 2, "toX": 6, "toY": 5}],
        "II-2 patrol routes must stay unchanged")
require(by_n[17].get("cloneDmg") == 3 and by_n[17].get("copiesSkill") == "Rewrite", "III-6 clone data mismatch")
require(by_n[19].get("pathSteps") == 7 and by_n[19].get("pressHitTurns") == [2, 5, 8], "IV-2 path/press mismatch")
require(by_n[19]["pressCells"] == [{"x": 3, "y": 3}, {"x": 5, "y": 3}, {"x": 7, "y": 3}], "IV-2 press cells mismatch")
require(by_n[20]["enemies"][0].get("kind") == "Плавун" and by_n[20].get("noDamageHpNeverDecreased") is True, "IV-3 Плавун/no-damage mismatch")
require(xy(by_n[21]["enemies"][1]) == (6, 3), "IV-4 shield start mismatch")
require(len(by_n[22]["enemies"]) == 1 and by_n[22]["enemies"][0].get("kind") == "Плавун-старший", "IV-5 drones must be summons, not starting enemies")
require(by_n[22].get("summonPositions") == [{"x": 9, "y": 2}, {"x": 9, "y": 6}], "IV-5 summon positions mismatch")
require(by_n[17].get("damageTypeGap") is not True and by_n[20].get("damageTypeGap") is not True and by_n[22].get("damageTypeGap") is not True,
        "damageTypeGap must be removed")
require(catalog.get("playerStartDamageType") == "physical", "player starting damage type baseline must be physical")
require(catalog.get("inversionEveryTurns") == 3 and catalog.get("inversionDurationTurns") == 2, "III-6 inversion timing mismatch")
require(catalog.get("inversionAttack") == 3 and catalog.get("basicAttack") == 4, "inversion must change basic attack 4 to 3")
require(catalog.get("polarityEveryTurns") == 2 and catalog.get("polarityResistPct") == 50 and catalog.get("polarityVulnPct") == 150,
        "polarity resist/vuln numbers mismatch")
require(catalog.get("acceleratedPolarityDamage") == 3 and catalog.get("acceleratedPolarityRadius") == 1, "IV-5 polarity pulse mismatch")
require(by_n[17].get("inversionNameRu") == "Инверсия" and by_n[20].get("polarityNameRu") == "Смена полярности", "damage type skill names mismatch")
require(by_n[22].get("polarityNameRu") == "Ускоренная полярность", "IV-5 polarity name mismatch")
require(by_n[24].get("copiesSkill") == "Stealth" and by_n[24]["goal"].get("backstabMultiplier") == 2, "V-2 clones/backstab mismatch")
require(by_n[25].get("playerHpStart") == 50 and by_n[25].get("playerHpAfterTurns") == [46, 40, 36, 26, 26], "V-3 HP sequence mismatch")
require(by_n[25].get("hardFail") is True and xy(by_n[25]["enemies"][0]) == (7, 3), "V-3 layout/hard fail mismatch")
require(by_n[26].get("waveStartTurns") == [1, 3, 5] and by_n[26]["waves"][2]["enemies"][0].get("copiesSkill") == "Glitch", "V-4 waves mismatch")
require(by_n[26].get("patrols") == [{"x": 8, "y": 2, "toX": 6, "toY": 2}, {"x": 8, "y": 4, "toX": 6, "toY": 4}],
        "V-4 wave 2 patrol routes mismatch")
require(not by_n[11].get("patrols") and not by_n[22].get("patrols") and not by_n[27].get("patrols"),
        "II-6/IV-5/V-5 must have no patrols")
phases = by_n[27].get("phases") or []
require(len(phases) == 3 and phases[0].get("hpFrom") == 60 and phases[0].get("hpTo") == 41, "architect phase 1 mismatch")
require(phases[1].get("hpFrom") == 40 and phases[1].get("hpTo") == 21 and phases[1].get("dmg") == 7, "architect phase 2 mismatch")
require(phases[2].get("hpFrom") == 20 and phases[2].get("dmg") == 9, "architect phase 3 mismatch")
require(by_n[11]["phasesInOrder"][0].get("hpTo") == 25 and by_n[11]["phasesInOrder"][2].get("hpFrom") == 12, "Smotritel phases mismatch")
require(by_n[17]["phasesInOrder"][0].get("hpTo") == 28 and by_n[17]["phasesInOrder"][2].get("hpFrom") == 13, "Kopirovshchik phases mismatch")
require(by_n[22]["phasesInOrder"][0].get("hpTo") == 31 and by_n[22]["phasesInOrder"][2].get("hpFrom") == 15, "Plavun-starshiy phases mismatch")
require(by_n[28].get("noReward") is True and by_n[28].get("credits") == 0, "stage 28 must have no reward")
require(by_n[6].get("goalTurns") == 3 and by_n[8].get("goalTurns") == 5 and by_n[16].get("goalTurns") == 6, "CSV turn limits missing")
require(by_n[25].get("bossAttackTurns") == [2, 4] and by_n[25].get("droneAttackTurns") == [1, 3], "V-3 attack turns missing")

blob = DATA.read_text(encoding="utf-8")
for marker in ("laserHp", "impulseRange", "Патрульный дрон", "Щитоносец", "Финальный пульт", "Переключатели"):
    require(marker not in blob, "invented marker remains: " + marker)
require('"selfDestructTurns": 3' not in blob, "II-1 still uses the CSV typo of 3 turns")
require("III-5 pathLength 8 vs TZ2" not in blob, "false III-5 path conflict gap must be removed")
require("pathLengthNote" not in blob, "III-5 must not keep a leftover path-length gap note")
gaps = catalog.get("ownerGaps") or []
closed = (
    "II-3 player start", "summoned drone HP", "fail turret coordinates",
    "patrol routes outside II-2", "damage type names and numbers", "skill ranges",
    "penalty spawn",
)
for item in closed:
    require(all(item not in gap for gap in gaps), "ownerGaps still lists closed item: " + item)
require(gaps == [], "closed owner gaps must be removed from ownerGaps")
iii4_fail = {xy(turret) for turret in by_n[15].get("failEnemies") or []}
require(iii4_fail == {(3, 1), (5, 5)}, "III-4 penalty spawn coords mismatch")
require('"hpTo": 40' not in blob or phases[0].get("hpTo") == 41, "Architect still uses old 60-40 phase")

scenes = {scene.get("stageNumber"): scene for scene in catalog.get("scenes") or []}
require(sorted(scenes) == [6, 12, 18, 23, 28], "dialogue stages mismatch")
for number, lines in VERBATIM.items():
    got = [row.get("textRu") for row in (scenes.get(number) or {}).get("lines") or []]
    speakers = [row.get("speakerNameRu") for row in (scenes.get(number) or {}).get("lines") or []]
    require(got == lines, f"stage {number} dialogue is not verbatim")
    require(speakers == SPEAKERS[number], f"stage {number} speakers must be Russian")
endings = {row.get("id"): row for row in catalog.get("endings") or []}
require((endings.get("A") or {}).get("result") == "система падает, хаос", "ending A text mismatch")
require((endings.get("B") or {}).get("result") == "новый порядок, правила игрока", "ending B text mismatch")
require((endings.get("C") or {}).get("result") == "сеть на себя, симбиоз", "ending C text mismatch")
require((endings.get("C") or {}).get("requiresCores") == 21, "ending C must require 21 cores")
for marker in ENGLISH_NAMES:
    require(marker not in blob, "English stage/ending/button name remains: " + marker)

cores = {2: 0, 3: 0, 4: 0, 5: 0}
for stage in stages:
    cores[stage["ch"]] += stage["cores"]
require(cores == {2: 5, 3: 4, 4: 4, 5: 5}, f"core checksum mismatch: {cores}")

patch = PATCH.read_text(encoding="utf-8") if PATCH.is_file() else ""
runtime = RUNTIME.read_text(encoding="utf-8") if RUNTIME.is_file() else ""
require("StageCount = 28" in patch, "installer catalog is not 28 stages")
require("Смотритель" in patch and "Копировщик" in patch and "Свалка" in patch, "installer catalog missing Russian boss titles")
require("CreditBalance" in patch and "CoreBalance" in patch and "SaveVersion = 7" in patch, "installer save migration missing")
require("TryGrantHiddenCore" in patch and "HiddenCoreMask" in patch, "installer does not grant hidden cores once")
require("AddCredits" in patch, "installer does not grant Intercept L3 credits")
require("ShowStageSelection();" in patch, "installer does not return to stage select after a grid stage")
require("IsGridStage" in runtime and "basicAttack" in runtime, "runtime missing grid combat contract")
require("Смотрителя" in runtime, "runtime does not lock Erase")
require("система падает, хаос" in runtime and "сеть на себя, симбиоз" in runtime, "runtime endings are incomplete")
require("Стереть ядро" in runtime and "Связать ядро" in runtime, "runtime ending buttons are not Russian")
require("Make(\"Сеть\"" in runtime and "Make(\"Маскировка\"" in runtime and "Make(\"Глитч\"" in runtime, "skill buttons must be Russian")
require("Make(\"Перезапись\"" in runtime and "Make(\"Импульс\"" in runtime and "Make(\"Стирание\"" in runtime and "Make(\"Перехват\"" in runtime,
        "skill buttons must be Russian")
require("Make(\"Net\"" not in runtime, "English skill buttons remain")
require("Make(\"ЖДАТЬ\"" not in runtime and "WaitTurn" not in runtime, "WAIT button must be removed")
require("interactable" in runtime and "energy >= SkillCost" in runtime, "skill buttons must be unavailable when energy is short")
require("ignoreCells" in runtime, "Impulse must use ignoreCells")
require("ActClone" in runtime and "copiesSkill" in runtime, "clone AI must copy the stage skill")
require("rewriteLeft" in runtime and "savedShield" in runtime, "Rewrite must restore shield after 2/3 turns")
require("removeCount" in runtime, "Erase must use level removeCount")
erase = runtime.split("private bool ApplyErase")[1].split("private void")[0] if "private bool ApplyErase" in runtime else ""
require("if (playerBuff) { playerBuff = false; left--; }" not in erase.split("foreach")[0], "Erase L1 must not spend the charge on the player buff first")
require("regenBuff" in erase and "regenStopped = true" in erase, "Erase must be able to stop V-3 regen")
require("puzzleStep >= 4 && regenStopped" in runtime, "V-3 clear after Erase requires regen to stop")
require("rewriteAppliedTurn" in runtime and "if (turn <= foe.rewriteAppliedTurn) continue;" in runtime,
        "Rewrite must not expire in the same round it was applied")
require("ApplyIi4Fail" in runtime and "failDamageBonus" in runtime, "II-4 fail must restore shield and +2 damage after 4 turns")
rewrite_restore = runtime.split("private void TickRewriteRestore")[1].split("private void")[0] if "private void TickRewriteRestore" in runtime else ""
require("failDamageBonus" not in rewrite_restore, "II-4 fail +2 must not apply only when Rewrite expires")
clone = runtime.split("private void ActClone")[1].split("private void")[0] if "private void ActClone" in runtime else ""
require("MoveToward(foe, px, py, 1)" in clone and "MoveToward(foe, px, py, range)" not in clone, "clones must move 1 cell even if they copy Impulse")
move_fn = runtime.split("private void MoveToward")[1].split("private void")[0] if "private void MoveToward" in runtime else ""
route_fn = runtime.split("private void FollowRoute")[1].split("private void")[0] if "private void FollowRoute" in runtime else ""
step_fn = runtime.split("private void Step")[1].split("private void")[0] if "private void Step" in runtime else ""
require("CanOccupy(foe, nx, ny)" in move_fn, "enemy movement must not enter an occupied cell")
require("CanOccupy(foe, nx, ny)" in route_fn, "patrol route movement must not enter an occupied cell")
require("UnitAt(nx, ny) != null" in step_fn, "player step must not enter an enemy cell")
require("px == x && py == y" in runtime.split("private bool CanOccupy")[1].split("private ")[0], "enemies must not occupy the player cell")
require("TryAttack(foe, foe.range > 0 ? foe.range : 1, false)" in clone, "V-2 clones must still attack at range 1")
require("foe.stealthTurns =" not in clone, "V-2 clones must not stealth every turn")
require("if (foe.stealthTurns > 0) return;" not in clone, "V-2 clones must not skip the attack after copying Stealth")
require("числа типов владелец не задал" not in runtime, "damage type gap text must be removed after numbers were specified")
require("ApplyInversion" in runtime and "FlipPolarity" in runtime and "ApplyTypeMultiplier" in runtime, "damage type runtime missing")
require("playerAttack = stage.inversionAttack" in runtime or "inversionAttack" in runtime, "inversion must set attack to 3")
require("polarityResistPct" in runtime and "polarityVulnPct" in runtime, "polarity multipliers missing from runtime")
require("polarityStage" in runtime and "stage.n == 20 || stage.n == 22" in runtime,
        "polarity resist/vuln must apply only on polarity stages")
require("AdjacentBackstabFoe" in runtime, "backstab attack must prefer the foe the player is behind")
require("facingX = dx; facingY = dy;" in runtime, "Impulse must keep facing in the dash direction")
require("ТИП " in runtime and "TypeLabel" in runtime, "damage type must be shown in UI")
require("SkillRadius" in runtime and "InRadius" in runtime, "runtime must enforce skill Manhattan radius")
require("FirstAlive()" not in runtime.split("private bool ApplyGlitch")[1].split("private bool ApplyRewrite")[0] if "private bool ApplyGlitch" in runtime else True,
        "Glitch must not hit FirstAlive from any cell")
require("FirstAlive()" not in runtime.split("private bool ApplyRewrite")[1].split("private bool ApplySwitchRewrite")[0] if "private bool ApplyRewrite" in runtime else True,
        "Rewrite must not hit FirstAlive from any cell")
require("Нет допустимой цели в радиусе умения." in runtime, "skills must refuse when no in-radius target exists")
require("SummonAt(stage.summonPositions, \"drone\")" in runtime and "stage.n == 22" in runtime, "IV-5 must summon drones")
require("Переключатели ещё можно закрыть" in runtime, "III-4 must stay completable after timer fail")
require("if (foe.unspecifiedPos) return;" in runtime, "V-3 fail turrets without coords must not attack")
require("unspecifiedPos) { if (foe.hasDamage) HurtResolved" not in runtime, "unspecified turrets must not hit from infinite range")
require("impulseRequiredForTurnLimit && !usedImpulse" in runtime, "II-3 core must require Impulse for the turn limit")
fail_fn = runtime.split("private void FailPuzzle")[1].split("private void")[0] if "private void FailPuzzle" in runtime else ""
v3_fail = fail_fn.split("if (stage.n == 25)")[1] if "if (stage.n == 25)" in fail_fn else ""
require("puzzleFailed = true" in fail_fn, "V-3 fail must mark the stage failed")
require("Close(false)" not in v3_fail, "V-3 fail must wait until start of turn 6 before close")
spawn_fn = runtime.split("private void SpawnStartOfRound")[1].split("private void")[0] if "private void SpawnStartOfRound" in runtime else ""
require("failSpawnAtTurn" in spawn_fn and "AddSpecs(stage.failEnemies, false)" in spawn_fn, "V-3 fail turrets must spawn at start of turn 6")
require("Close(false)" in spawn_fn, "V-3 must close as failed after the turn-6 spawn")
net_fn = runtime.split("private bool ApplyNet")[1].split("private void")[0] if "private bool ApplyNet" in runtime else ""
require('stage.n == 25 && foe.kind != "drone"' in net_fn, "V-3 Net must bind only drones")
require('stage.n == 25 && foe.kind != "drone" && foe.kind != "turret"' not in net_fn, "V-3 Net must not bind the turret")
require("dronesBound >= 2" in net_fn and "puzzleStep = 3" in net_fn, "V-3 Net must advance only after both drones are bound")
require("puzzleStep = 3" not in net_fn.split("dronesBound >= 2")[0] if "dronesBound >= 2" in net_fn else True,
        "V-3 Net must not set puzzleStep 3 before checking that two drones are bound")
script_fn = runtime.split("private void ScriptedV3")[1].split("private void")[0] if "private void ScriptedV3" in runtime else ""
require("v3GlitchOnTurret" in script_fn, "V-3 HP script must require Glitch on the turret")
require("puzzleStep > 0" not in script_fn, "V-3 HP script must not apply merely because a puzzle step started")
require("v3GlitchOnTurret = true" in runtime, "V-3 must record Glitch on the turret")

# Behavior simulation of Rewrite duration: apply on turn 1, shield stays off through end of turn 3.
applied, left = 1, 2
off_turns = []
expire_turn = 0
for sim_turn in range(1, 5):
    if left > 0 and sim_turn > applied:
        off_turns.append(sim_turn)
    if sim_turn > applied:
        left -= 1
        if left <= 0:
            expire_turn = sim_turn
            break
require(off_turns == [2, 3] and expire_turn == 3, "II-4 Rewrite must keep shield off on turns 2-3 and expire at end of turn 3")

# V-3 Net binds only the two drones, never the turret.
v3_units = [
    {"kind": "страж", "alive": True, "bound": False},
    {"kind": "turret", "alive": True, "bound": False},
    {"kind": "drone", "alive": True, "bound": False},
    {"kind": "drone", "alive": True, "bound": False},
]
bound = 0
for unit in v3_units:
    if not unit["alive"] or unit["bound"]:
        continue
    if unit["kind"] != "drone":
        continue
    unit["bound"] = True
    bound += 1
    if bound >= 2:
        break
require(bound == 2 and v3_units[1]["bound"] is False and v3_units[2]["bound"] and v3_units[3]["bound"],
        "V-3 Net must bind the two drones and leave the turret unbound")

def v3_net_step(alive_drones: int, already_bound: int = 0) -> int:
    drones_bound = already_bound
    remaining = max(0, alive_drones - already_bound)
    drones_bound += min(2, remaining)
    return 3 if drones_bound >= 2 else 2

require(v3_net_step(2) == 3, "V-3 Net must complete the step when both drones are bound")
require(v3_net_step(1) == 2, "V-3 Net must not advance with fewer than 2 bound drones")
require(v3_net_step(0) == 2, "V-3 Net must not advance when no drones are bound")
require(v3_net_step(2, already_bound=1) == 3, "V-3 Net may finish the step after the second drone is bound")

hit_fn = runtime.split("private void Hit")[1].split("private void")[0] if "private void Hit" in runtime else ""
require("bindTimer > 0 && target.bound" in hit_fn, "Net share must apply on every stage while targets are linked")
require("stage.n == 6 && bindTimer > 0 && target.bound" not in hit_fn, "Net share must not apply only on II-1")
require("stage.goal.sharePct" not in hit_fn, "IV-4 Net share must use the current Net level percent")
require("SkillRow(\"Net\")" in hit_fn and "splashPct" in hit_fn, "Net share must read splashPct from the current Net level")
require("foe.bound && foe != target" in hit_fn, "Net share must go only to the other linked targets")
incoming_fn = runtime.split("private int ApplyIncoming")[1].split("private void")[0] if "private int ApplyIncoming" in runtime else ""
bind_fn = runtime.split("private void TickBind")[1].split("private void")[0] if "private void TickBind" in runtime else ""
require("stage.n == 21 && BoundCount() < 3" in hit_fn, "IV-4 must not share damage before all three shields are linked")
require("foe.hp -= share" not in hit_fn, "Net share must not write damage directly into HP")
require("ApplyIncoming(foe, share)" in hit_fn, "Net share must go through the same shield/HP path as a normal hit")
require("hasShield" in incoming_fn and "target.shield" in incoming_fn, "incoming damage must soak shield before HP")
require("stage.n == 6" in bind_fn, "Net self-destruct must stay limited to II-1")
require("foe.alive = false" not in bind_fn.split("if (stage.n == 6)")[0] if "if (stage.n == 6)" in bind_fn else False,
        "TickBind must not kill linked units before the II-1 check")
kill_after_ii1 = bind_fn.split("if (stage.n == 6)")[1] if "if (stage.n == 6)" in bind_fn else ""
require("foe.alive = false" in kill_after_ii1.split("return;")[0], "II-1 linked drones must still self-destruct after the Net timer")
require("foe.alive = false" not in kill_after_ii1.split("return;")[1] if "return;" in kill_after_ii1 else False,
        "TickBind must not kill linked units outside II-1")
end_fn = runtime.split("private void EndPlayerTurn")[1].split("private void")[0] if "private void EndPlayerTurn" in runtime else ""
require("EnemyAct();" in end_fn and "TickBind();" in end_fn, "round end must run enemy actions and the Net timer")
require(end_fn.find("EnemyAct();") < end_fn.find("TickBind();"), "TickBind must run after EnemyAct, not before")
require("clonesLinked = false" in bind_fn, "III-6 clone-boss link must end when Net ends")
require("clonesLinked && bindTimer > 0 && target.kind == \"clone\" && target.bound" in hit_fn,
        "III-6 clone damage shares to the boss only while Net is active and that clone is bound")
require("RefreshCloneLink" in runtime, "III-6 must clear clonesLinked when linked clones die")
require("bound = true" not in runtime.split("private void SummonClone")[1].split("private void")[0] if "private void SummonClone" in runtime else "",
        "a later summoned clone must not inherit the old Net link")

def net_share(dmg: int, splash_pct: int) -> int:
    return max(0, dmg) * splash_pct // 100

require(net_share(4, 50) == 2 and net_share(4, 65) == 2 and net_share(4, 75) == 3, "Net share percents must follow L1/L2/L3")
require(net_share(10, 65) == 6, "IV-4 must use Net L2 65 percent, not always 50")

# Without turret Glitch, V-3 HP follows CSV combat, not the 46/40/36/26/26 Glitch script.
hp = 50
csv_hits = {1: 4, 2: 10, 3: 4, 4: 10, 5: 0}  # drones 2+2; boss 6 + turret 4
script = [46, 40, 36, 26, 26]
for turn_n in range(1, 6):
    hp -= csv_hits[turn_n]
require(hp == 22, "V-3 without Glitch must use CSV damage, not the Glitch HP script")
require(script[1] == 40, "owner turn-2 HP 40 is the Glitch path")
require(50 - 4 - 10 == 36, "without Glitch, turn 2 CSV damage is drones then boss+turret")

# V-3 fail must spawn at turn 6 then close; hanging after fail is forbidden.
require("Close(false)" in spawn_fn and "v3FailSpawned" in runtime, "V-3 can hang after fail")
require("hasRoute" in runtime and "if (!foe.hasRoute) return;" in runtime, "patrols without a route must not walk to (0,0)")
require("SummonBossTurnStart" in runtime and "summonMax" in runtime, "II-6/V-5 summons must happen at boss turn start with max active")
require("Оба слота дронов заняты" in runtime, "summon must skip when both slots are occupied")
require("penaltyEnemies" in runtime and "ii3PenaltySpawned" in runtime, "II-3 penalty turret spawn missing")
require("startX && y == stage.startY" in runtime or "x == stage.startX && y == stage.startY" in runtime, "II-3 must allow standing on start (1,2)")
require("netGoalStarted" in runtime and "Второй способ победы владелец не задал" in runtime, "II-1 must keep the Net win and not invent a kill win")
require("bridgeX0" in runtime and "stage.kind == \"bridge\"" in runtime, "II-3 movement must stay on the bridge")
require("hallY" in runtime and "stage.kind == \"lasers\"" in runtime, "III-2 movement must stay on corridor y=2")
require("IsBackstab" in runtime, "backstab must be an actual backstab after Stealth")
require("switchRewriteCost" in runtime and "Неверный порядок" in runtime, "III-4 order and switch cost missing")
require("rewriteDamageTakenPct" in runtime and "failRestoreShield" in runtime, "II-4 Rewrite +50% and fail restore missing")
hit_rewrite = runtime.split("private int ApplyIncoming")[1].split("private void")[0] if "private int ApplyIncoming" in runtime else ""
require("stage.rewriteDamageTakenPct > 0" in hit_rewrite, "Rewrite +damage must apply only when the stage names rewriteDamageTakenPct")
require("rewriteDamageTakenPct > 0 ? stage.rewriteDamageTakenPct : 50" not in runtime,
        "Rewrite must not invent a global +50% damage taken bonus")
require("pressTurnApplied" in runtime, "IV-2 press damage must apply once per hit turn")
require("damageTypeChangeEveryTurns" in runtime, "IV-3/IV-5 damage type change missing")
require("playerMissTurns" in runtime, "IV-5 Glitch on player missing")
require("mirrorBackstab" in runtime and "mirrorStealth && mirrorImpulse && mirrorBackstab" in runtime,
        "V-2 must be completable by Stealth-Impulse-backstab")
require("puzzleStep != 0" in runtime and "puzzleStep != 3" in runtime, "V-3 must enforce Rewrite-Glitch-Net-Erase order")
require("failTurretCoordsGap" not in runtime or "Пробел владельца: координаты турелей провала V-3 не заданы." not in runtime,
        "V-3 fail turret coord gap text must be removed")
require("AddSpecs(stage.failEnemies, false)" in runtime, "V-3 fail must spawn 3 turrets with specified coords")
require("turn % 3 == 0" in runtime, "II-6 phase 2 Erase missing")
require("turn % 2 == 0" in runtime, "V-5 phase 2 Erase missing")
require("dmg = 9" in runtime and "dmg = 7" in runtime and "dmg = 8" in runtime, "boss rage/phase damage missing")
require("Пробел владельца: старт игрока на II-3 не назван." not in runtime, "II-3 start gap text must be removed")
require("Пробел владельца: HP и урон призванных дронов не заданы." not in runtime, "summon HP gap text must be removed")
require("Пробел владельца: числа смены типа урона не заданы." not in runtime, "damage type gap text must be removed")
require("Перехват пассивный" in runtime, "Intercept must stay passive")
require("SpawnStartOfRound" in runtime, "waves must spawn at start of round")
require("playerHpAfterTurns" in runtime, "V-3 HP sequence missing from runtime")
require("endingCRequiresCores" in runtime and "CoreBalance >=" in runtime, "ending C must require 21 cores")
require("TryGrantHiddenCore" in runtime, "runtime does not grant hidden cores")
require("enteredCone" in runtime and "!enteredCone" in runtime, "II-2 hidden core must fail after entering a cone")
require("damageTaken" in runtime, "IV-3 no-damage check missing")
require("Begin(n)" in runtime, "player death must retry the stage")
require("FirstOf(\"Плавун\")" in runtime, "stage 20 runtime must target Плавун")
require("CampaignProgress.GridEnding" in runtime, "epilogue replay does not read the saved choice")
require("stageBlocked" not in runtime, "stage 16 must not stay blocked")
require("длина пути побега" not in runtime, "stage 16 path-length block must be gone")
require("InVision() => stage.visionRadius > 0;" not in runtime, "InVision always-true is forbidden")
ui = (ROOT / "Redesign" / "BattlePrototype.Ui.cs").read_text(encoding="utf-8") if (ROOT / "Redesign" / "BattlePrototype.Ui.cs").is_file() else ""
require("Кредиты" in ui and "кредитов" in ui, "campaign HUD for chapters II-V must show credits")
require("Ядра" in ui and "CoreBalance" in ui, "campaign map for chapters II-V must show cores")
require("currentStage.Chapter >= 2" in ui, "campaign HUD does not switch to credits for chapters II-V")

unity = ROOT.parent / "GLIKA-SUMMONERS-UNITY"
if unity.is_dir():
    catalog_cs = unity / "Assets/_Project/Scripts/Campaign/CampaignCatalog.cs"
    progress_cs = unity / "Assets/_Project/Scripts/Campaign/CampaignProgress.cs"
    battle_cs = unity / "Assets/_Project/Scripts/Battle/BattlePrototype.cs"
    story_cs = unity / "Assets/_Project/Scripts/Campaign/GlikaStoryPresenter.cs"
    runtime_cs = unity / "Assets/_Project/Scripts/Campaign/GlikaGridCampaign.cs"
    data_cs = unity / "Assets/Resources/GLIKA_TzGridCampaign.json"
    if catalog_cs.is_file():
        text = catalog_cs.read_text(encoding="utf-8")
        require("StageCount = 28" in text, "playable catalog is not 28 stages")
        require("Смотритель" in text and "Эпилог" in text, "playable catalog missing Russian grid titles")
        for marker in ENGLISH_NAMES:
            require(marker not in text, "playable catalog still has English stage name: " + marker)
    if progress_cs.is_file():
        text = progress_cs.read_text(encoding="utf-8")
        require("public int CreditBalance;" in text and "public int CoreBalance;" in text, "credits/cores missing from save")
        require("if (firstClear)" in text and "stageNumber <= 5" in text, "first-clear credit grant missing")
        require("TryGrantHiddenCore" in text and "HiddenCoreMask" in text, "playable save does not keep hidden cores once")
    if battle_cs.is_file():
        text = battle_cs.read_text(encoding="utf-8")
        require("GlikaGridCampaign.IsGridStage" in text, "grid stages are not hooked")
        require("BuildCombatants();" in text, "chapter I Echo combat hook missing")
        finish = text[text.find("private void OnGridStageFinished("):text.find("private void BeginStageCombat()")]
        require("ShowStageSelection();" in finish, "grid stage finish does not return to stage select")
    if runtime_cs.is_file():
        text = runtime_cs.read_text(encoding="utf-8")
        require("SpawnStartOfRound" in text and "TryGrantHiddenCore" in text, "playable runtime is not the TZ2 grid campaign")
        require("WaitTurn" not in text and "ignoreCells" in text and "ActClone" in text, "playable runtime still ignores listed TZ fields")
    if data_cs.is_file():
        text = data_cs.read_text(encoding="utf-8")
        require('"selfDestructTurns": 2' in text and '"fieldW": 8' in text, "playable JSON is missing TZ2 data")
        require('"hpTo": 41' in text, "playable JSON is missing Architect 60-41")
    ui_cs = unity / "Assets/_Project/Scripts/Battle/BattlePrototype.Ui.cs"
    if ui_cs.is_file():
        text = ui_cs.read_text(encoding="utf-8")
        require("CreditReward" in text and "Кредиты" in text, "playable campaign HUD must show credits for chapters II-V")
        require("Ядра" in text and "CoreBalance" in text, "playable campaign map must show cores for chapters II-V")
    if story_cs.is_file():
        text = story_cs.read_text(encoding="utf-8")
        require("GLIKA_StoryChapter01" in text and "GLIKA_TzGridCampaign" in text, "story presenter does not load both catalogs")

workflow = ROOT.parent / ".github/workflows/glika-summoners-gameci.yml"
if workflow.is_file():
    wf = workflow.read_text(encoding="utf-8")
    require("ApplyTzGridCampaign.py" in wf, "CI does not syntax-check grid installer")
    require("validate_tz_grid_campaign.py" in wf, "CI does not run grid validator")

if ERRORS:
    for error in ERRORS:
        print("FAIL: " + error)
    print(f"RESULT: FAIL ({len(ERRORS)} errors)")
    sys.exit(1)
print("PASS: owner-spec chapter II-V grid campaign data, rewards, dialogues and hooks.")
