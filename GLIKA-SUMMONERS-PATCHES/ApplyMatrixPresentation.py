#!/usr/bin/env python3
"""Replace leftover fantasy presentation with GLIKA MATRIX titles.

Keeps stage numbers, enemy IDs, rewards, arena IDs and save schema.
Does not invent chapter 2-5 dialogues, bosses or skill numbers.
"""
from __future__ import annotations

from pathlib import Path

PATCH = Path(__file__).resolve().parent
PROJECT = PATCH.parent / "GLIKA-SUMMONERS-UNITY"
CATALOG = PROJECT / "Assets/_Project/Scripts/Campaign/CampaignCatalog.cs"
ACHIEVEMENTS = PROJECT / "Assets/_Project/Scripts/Campaign/AchievementCatalog.cs"
LOCALIZATION = PROJECT / "Assets/_Project/Scripts/UI/GlikaRussianLocalization.cs"
UI = PROJECT / "Assets/_Project/Scripts/Battle/BattlePrototype.Ui.cs"
COLLECTION = PROJECT / "Assets/_Project/Scripts/Summoning/CollectionRosterPanel.cs"
SUMMON = PROJECT / "Assets/_Project/Scripts/Summoning/SummonService.cs"
BATTLE = PROJECT / "Assets/_Project/Scripts/Battle/BattlePrototype.cs"

STAGE_TITLES = (
    (1, "First Signal", "Первый сигнал"),
    (2, "Overgrown Path", "Зелёный коридор"),
    (3, "Broken Stones", "Осколки памяти"),
    (4, "Cold Front", "Ложный рассвет"),
    (5, "Cinder Alpha", "Нулевой страж"),
    (6, "Deepwood Echo", "Свободные"),
    (7, "Stonewake", "Свободные"),
    (8, "Shattered Frost", "Свободные"),
    (9, "Storm Crossing", "Свободные"),
    (10, "Mossheart Colossus", "Свободные"),
    (11, "Frozen Ruins", "Хранители Ядра"),
    (12, "Voltage Field", "Хранители Ядра"),
    (13, "Ancient Guardians", "Хранители Ядра"),
    (14, "Last Stand", "Хранители Ядра"),
    (15, "The Matrix Sovereign", "Хранители Ядра"),
)

FANTASY_MARKERS = (
    "Overgrown Path",
    "Broken Stones",
    "Cold Front",
    "Deepwood Echo",
    "Stonewake",
    "Shattered Frost",
    "Storm Crossing",
    "Ancient Guardians",
    "Last Stand",
    "Frozen Ruins",
    "Mossheart Colossus",
    "ЗАРОСШАЯ ТРОПА",
    "РАЗБИТЫЕ КАМНИ",
    "ХОЛОДНЫЙ ФРОНТ",
    "ЭХО ГЛУБОКОГО ЛЕСА",
    "КАМЕННОЕ ПРОБУЖДЕНИЕ",
    "РАСКОЛОТЫЙ ЛЁД",
    "ПЕРЕПРАВА БУРИ",
    "ДРЕВНИЕ ХРАНИТЕЛИ",
    "ПОСЛЕДНИЙ РУБЕЖ",
    "ЗАМЁРЗШИЕ РУИНЫ",
    "КОЛОСС МОХОВОГО СЕРДЦА",
    "Сердце Глубоколесья",
    "Heart of Deepwood",
    "The Matrix Sovereign",
    "Владыка Матрицы",
    "ВЛАДЫКА МАТРИЦЫ",
)

LOCALIZATION_REPLACEMENTS = (
    ('["OVERGROWN PATH"]="ЗАРОСШАЯ ТРОПА"', '["OVERGROWN PATH"]="ЗЕЛЁНЫЙ КОРИДОР"'),
    ('["BROKEN STONES"]="РАЗБИТЫЕ КАМНИ"', '["BROKEN STONES"]="ОСКОЛКИ ПАМЯТИ"'),
    ('["COLD FRONT"]="ХОЛОДНЫЙ ФРОНТ"', '["COLD FRONT"]="ЛОЖНЫЙ РАССВЕТ"'),
    ('["DEEPWOOD ECHO"]="ЭХО ГЛУБОКОГО ЛЕСА"', '["DEEPWOOD ECHO"]="СВОБОДНЫЕ"'),
    ('["STONEWAKE"]="КАМЕННОЕ ПРОБУЖДЕНИЕ"', '["STONEWAKE"]="СВОБОДНЫЕ"'),
    ('["SHATTERED FROST"]="РАСКОЛОТЫЙ ЛЁД"', '["SHATTERED FROST"]="СВОБОДНЫЕ"'),
    ('["STORM CROSSING"]="ПЕРЕПРАВА БУРИ"', '["STORM CROSSING"]="СВОБОДНЫЕ"'),
    ('["VOLTAGE FIELD"]="ПОЛЕ НАПРЯЖЕНИЯ"', '["VOLTAGE FIELD"]="ХРАНИТЕЛИ ЯДРА"'),
    ('["ANCIENT GUARDIANS"]="ДРЕВНИЕ ХРАНИТЕЛИ"', '["ANCIENT GUARDIANS"]="ХРАНИТЕЛИ ЯДРА"'),
    ('["LAST STAND"]="ПОСЛЕДНИЙ РУБЕЖ"', '["LAST STAND"]="ХРАНИТЕЛИ ЯДРА"'),
    ('["FROZEN RUINS"]="ЗАМЁРЗШИЕ РУИНЫ"', '["FROZEN RUINS"]="ХРАНИТЕЛИ ЯДРА"'),
    ('["CINDER ALPHA"]="ПЕПЕЛЬНЫЙ АЛЬФА"', '["CINDER ALPHA"]="НУЛЕВОЙ СТРАЖ"'),
    ('["MOSSHEART COLOSSUS"]="КОЛОСС МОХОВОГО СЕРДЦА"', '["MOSSHEART COLOSSUS"]="СВОБОДНЫЕ"'),
    ('["Ashes of the Alpha"]="Пепел Альфы"', '["Ashes of the Alpha"]="Нулевой страж"'),
    ('["Heart of Deepwood"]="Сердце Глубоколесья"', '["Heart of Deepwood"]="Свободные"'),
    ('["Defeat Cinder Alpha."]="Победите Пепельного Альфу."',
     '["Defeat Cinder Alpha."]="Победите Нулевого стража."'),
    ('["Defeat the Mossheart Colossus."]="Победите Колосса Мохового Сердца."',
     '["Defeat the Mossheart Colossus."]="Пройдите главу «Свободные»."'),
    ('["VERDANT RENEWAL"]="ЖИВОЕ ВОЗРОЖДЕНИЕ"', '["VERDANT RENEWAL"]="ВОССТАНОВЛЕНИЕ ОТРЯДА"'),
    ('["ROOT MEND"]="ЛЕЧЕНИЕ КОРНЯМИ"', '["ROOT MEND"]="ВОССТАНОВЛЕНИЕ"'),
    ('["ANCIENT REGENERATION"]="ДРЕВНЕЕ ВОССТАНОВЛЕНИЕ"',
     '["ANCIENT REGENERATION"]="ВОССТАНОВЛЕНИЕ"'),
    ('[" uses ROOT MEND: "]=" применяет «Лечение корнями»: "',
     '[" uses ROOT MEND: "]=" применяет «Восстановление»: "'),
    ('[" casts ANCIENT REGENERATION!"]=" применяет «Древнее восстановление»!"',
     '[" casts ANCIENT REGENERATION!"]=" применяет «Восстановление»!"'),
    ('[" calls VERDANT RENEWAL. "]=" призывает «Живое возрождение». "',
     '[" calls VERDANT RENEWAL. "]=" применяет «Восстановление отряда». "'),
    ('["VERDANT RENEWAL IS UNNECESSARY — ALL LIVING GUARDIANS ARE AT FULL HEALTH."]="ВОЗРОЖДЕНИЕ ЛЕСА НЕ ТРЕБУЕТСЯ — ЗДОРОВЬЕ ВСЕХ ЖИВЫХ ХРАНИТЕЛЕЙ ВОССТАНОВЛЕНО."',
     '["VERDANT RENEWAL IS UNNECESSARY — ALL LIVING GUARDIANS ARE AT FULL HEALTH."]="ВОССТАНОВЛЕНИЕ НЕ ТРЕБУЕТСЯ — ЗДОРОВЬЕ ВСЕХ ЖИВЫХ СОЮЗНИКОВ ПОЛНОЕ."'),
    ('["Ancient Deepwood Tree"]="Древо Глубоколесья"',
     '["Ancient Deepwood Tree"]="Цифровой каркас"'),
    ('["Deepwood Canopy"]="Кроны Глубоколесья"',
     '["Deepwood Canopy"]="Сетка сектора"'),
    ('["Emerald Valley Monolith"]="Монолит Изумрудной долины"',
     '["Emerald Valley Monolith"]="Монолит узла"'),
    ('["Frozen Ruins Battlefield"]="Поле боя «Замёрзшие руины»"',
     '["Frozen Ruins Battlefield"]="Поле боя «Хранители Ядра»"'),
    ('["Deepwood Battlefield"]="Поле боя «Глубоколесье»"',
     '["Deepwood Battlefield"]="Поле боя «Свободные»"'),
    ('["Emerald Battlefield"]="Изумрудное поле боя"',
     '["Emerald Battlefield"]="Поле боя «Первый взмах»"'),
    ('["GUARDIAN CODEX"]="КОДЕКС ХРАНИТЕЛЕЙ"', '["GUARDIAN CODEX"]="КОДЕКС ЭХА"'),
    ('["GLIKA GUARDIAN CODEX"]="КОДЕКС ХРАНИТЕЛЕЙ GLIKA"',
     '["GLIKA GUARDIAN CODEX"]="КОДЕКС ЭХА GLIKA"'),
    ('["Guardian Ascension"]="Вознесение хранителя"',
     '["Guardian Ascension"]="Вознесение Эха"'),
    ('["Equip all five guardians."]="Экипируйте всех пятерых хранителей."',
     '["Equip all five guardians."]="Экипируйте всех пятерых Эхо."'),
    ('["Raise any guardian to level 5."]="Повысьте уровень любого хранителя до пятого."',
     '["Raise any guardian to level 5."]="Повысьте уровень любого Эха до пятого."'),
    ('["GUARDIAN: "]="ХРАНИТЕЛЬ: "', '["GUARDIAN: "]="ЭХО: "'),
    ('["Living defensive weave."]="Живое защитное плетение."',
     '["Living defensive weave."]="Защитная оболочка."'),
    ('["Heavy ancient armour."]="Тяжёлая древняя броня."',
     '["Heavy ancient armour."]="Тяжёлая броня."'),
    ('["Crownward"]="Стражи короны"', '["Crownward"]="Код Реальности"'),
    ('["Wildborn"]="Дети леса"', '["Wildborn"]="Код Реальности"'),
    ('["Stoneforged"]="Каменные кузнецы"', '["Stoneforged"]="Код Реальности"'),
    ('["Arcanum"]="Арканум"', '["Arcanum"]="Код Реальности"'),
    ('["Umbral"]="Сумрачные"', '["Umbral"]="Код Реальности"'),
    ('["Squire\'s Cut"]="Удар оруженосца"', '["Squire\'s Cut"]="Удар"'),
    ('["Field Remedy"]="Полевое лечение"', '["Field Remedy"]="Лечение"'),
    ('["Quick Bolt"]="Быстрый разряд"', '["Quick Bolt"]="Удар"'),
    ('["Brace"]="Стойка"', '["Brace"]="Щит"'),
    ('["Rootsong"]="Песнь корней"', '["Rootsong"]="Лечение"'),
    ('["Rime Fang"]="Ледяной клык"', '["Rime Fang"]="Удар"'),
    ('["Thorn Shot"]="Горящий шип"', '["Thorn Shot"]="Поджог"'),
    ('["Sprout Wisp"]="Дух ростка"', '["Sprout Wisp"]="Удар"'),
    ('["Granite Guard"]="Гранитная защита"', '["Granite Guard"]="Щит"'),
    ('["Hammer Arc"]="Дуга молота"', '["Hammer Arc"]="Удар"'),
    ('["Frost Spark"]="Морозная искра"', '["Frost Spark"]="Удар"'),
    ('["Rallying Sign"]="Боевой знак"', '["Rallying Sign"]="Усиление"'),
    ('["Shadow Nick"]="Теневой порез"', '["Shadow Nick"]="Удар"'),
    ('["Static Hex"]="Грозовая порча"', '["Static Hex"]="Удар"'),
    ('["Dusk Ward"]="Сумеречный оберег"', '["Dusk Ward"]="Щит"'),
    ('["Banner of Dawn"]="Знамя рассвета"', '["Banner of Dawn"]="Усиление"'),
    ('["Briar Volley"]="Залп шипов"', '["Briar Volley"]="Удар"'),
    ('["Faultline"]="Разлом"', '["Faultline"]="Удар"'),
    ('["Glass Comet"]="Стеклянная комета"', '["Glass Comet"]="Заморозка"'),
    ('["Night Circuit"]="Ночной контур"', '["Night Circuit"]="Оглушение"'),
    ('["Oathwall"]="Стена клятвы"', '["Oathwall"]="Щит"'),
    ('["Ember Balm"]="Тёплый бальзам"', '["Ember Balm"]="Лечение"'),
    ('["Twin Wisps"]="Два духа"', '["Twin Wisps"]="Удар"'),
    ('["Winter Grace"]="Милость зимы"', '["Winter Grace"]="Лечение"'),
    ('["Ancient Bark"]="Древняя кора"', '["Ancient Bark"]="Щит"'),
    ('["Cinder Veil"]="Пепельная завеса"', '["Cinder Veil"]="Удар"'),
    ('["Storm Prism"]="Грозовая призма"', '["Storm Prism"]="Удар"'),
    ('["Astral Familiar"]="Звёздный спутник"', '["Astral Familiar"]="Удар"'),
    ('["Citadel March"]="Марш цитадели"', '["Citadel March"]="Усиление"'),
    ('["Solar Verdict"]="Приговор солнца"', '["Solar Verdict"]="Удар"'),
    ('["INFERNO CLAW"]="АДСКИЙ КОГОТЬ"', '["INFERNO CLAW"]="ПОДЖОГ"'),
    ('["STONE AEGIS"]="КАМЕННАЯ ЭГИДА"', '["STONE AEGIS"]="ЩИТ"'),
    ('["GLACIAL LOCK"]="ЛЕДЯНАЯ ОКОВА"', '["GLACIAL LOCK"]="ЗАМОРОЗКА"'),
    ('["BRUM\'S STONE AEGIS IS AT MAXIMUM CAPACITY ("]="КАМЕННАЯ ЭГИДА BRUM ДОСТИГЛА ПРЕДЕЛЬНОЙ ЁМКОСТИ ("',
     '["BRUM\'S STONE AEGIS IS AT MAXIMUM CAPACITY ("]="ЩИТ БРУМА ДОСТИГ ПРЕДЕЛА ("'),
    ('[" raises STONE AEGIS: +"]=" поднимает «Каменную эгиду»: +"',
     '[" raises STONE AEGIS: +"]=" поднимает «Щит»: +"'),
    ('{"GUARDIAN: ", "ХРАНИТЕЛЬ: "}', '{"GUARDIAN: ", "ЭХО: "}'),
    ('["THE MATRIX SOVEREIGN"]="ВЛАДЫКА МАТРИЦЫ"', '["THE MATRIX SOVEREIGN"]="ХРАНИТЕЛИ ЯДРА"'),
    ('["MATRIX SOVEREIGN"]="ВЛАДЫКА МАТРИЦЫ"', '["MATRIX SOVEREIGN"]="ХРАНИТЕЛИ ЯДРА"'),
    ('["ACHIEVEMENTS  //  MATRIX LEGACY"]="ДОСТИЖЕНИЯ  //  НАСЛЕДИЕ МАТРИЦЫ"',
     '["ACHIEVEMENTS  //  MATRIX LEGACY"]="ДОСТИЖЕНИЯ  //  КОД РЕАЛЬНОСТИ"'),
    ('["End of the Matrix"]="Конец Матрицы"', '["End of the Matrix"]="Хранители Ядра"'),
    ('["Matrix Core"]="Ядро Матрицы"', '["Matrix Core"]="Ядро"'),
    ('[" unleashes MATRIX PULSE!"]=" высвобождает «Импульс Матрицы»!"',
     '[" unleashes MATRIX PULSE!"]=" наносит удар!"'),
    ('["MATRIX PULSE"]="ИМПУЛЬС МАТРИЦЫ"', '["MATRIX PULSE"]="УДАР"'),
    ('["Emerald Cloak"]="Изумрудный плащ"', '["Emerald Cloak"]="Плащ"'),
)


def replace_once(source: str, old: str, new: str, label: str) -> str:
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"ApplyMatrixPresentation: expected exactly one {label}, found {count}")
    return source.replace(old, new, 1)


if not PROJECT.is_dir():
    raise SystemExit("ApplyMatrixPresentation: disposable Unity copy is missing")
for path in (CATALOG, ACHIEVEMENTS, LOCALIZATION, UI, COLLECTION, SUMMON, BATTLE):
    if not path.is_file():
        raise SystemExit("ApplyMatrixPresentation: missing " + str(path))
ui = UI.read_text(encoding="utf-8")
if "ПЕРВЫЙ ВЗМАХ" not in ui or ("ХРАНИТЕЛИ ЯДРА" not in ui and "ТУМАННЫЙ УЗЕЛ" not in ui):
    raise SystemExit("ApplyMatrixPresentation: Matrix chapter labels are missing from battle UI")

catalog = CATALOG.read_text(encoding="utf-8")
if 'Stage(1, "Первый сигнал"' not in catalog:
    for number, old, new in STAGE_TITLES:
        catalog = replace_once(
            catalog,
            f'Stage({number}, "{old}"',
            f'Stage({number}, "{new}"',
            old,
        )
    CATALOG.write_text(catalog, encoding="utf-8")
catalog = CATALOG.read_text(encoding="utf-8")
if 'Stage(15, "Владыка Матрицы"' in catalog:
    catalog = replace_once(
        catalog,
        'Stage(15, "Владыка Матрицы"',
        'Stage(15, "Хранители Ядра"',
        "stage 15 Matrix leftover",
    )
    CATALOG.write_text(catalog, encoding="utf-8")

achievements = ACHIEVEMENTS.read_text(encoding="utf-8")
if "Heart of Deepwood" in achievements:
    achievements = replace_once(
        achievements,
        'new AchievementDefinition("CINDER_FALL", "Ashes of the Alpha", "Defeat Cinder Alpha.")',
        'new AchievementDefinition("CINDER_FALL", "Нулевой страж", "Победите Нулевого стража.")',
        "cinder achievement",
    )
    achievements = replace_once(
        achievements,
        'new AchievementDefinition("DEEPWOOD", "Heart of Deepwood", "Defeat the Mossheart Colossus.")',
        'new AchievementDefinition("DEEPWOOD", "Свободные", "Пройдите главу «Свободные».")',
        "deepwood achievement",
    )
    achievements = replace_once(
        achievements,
        'new AchievementDefinition("FIRST_SIGNAL", "First Signal", "Complete stage 1.")',
        'new AchievementDefinition("FIRST_SIGNAL", "Первый сигнал", "Пройдите первый этап.")',
        "first signal achievement",
    )
    ACHIEVEMENTS.write_text(achievements, encoding="utf-8")

achievements = ACHIEVEMENTS.read_text(encoding="utf-8")
if "Guardian Ascension" in achievements:
    achievements = replace_once(
        achievements,
        'new AchievementDefinition("ARMED_TEAM", "Fully Equipped", "Equip all five guardians.")',
        'new AchievementDefinition("ARMED_TEAM", "Полное снаряжение", "Экипируйте всех пятерых Эхо.")',
        "armed achievement",
    )
    achievements = replace_once(
        achievements,
        'new AchievementDefinition("ASCENSION", "Guardian Ascension", "Raise any guardian to level 5.")',
        'new AchievementDefinition("ASCENSION", "Вознесение Эха", "Повысьте уровень любого Эха до пятого.")',
        "ascension achievement",
    )
    ACHIEVEMENTS.write_text(achievements, encoding="utf-8")

achievements = ACHIEVEMENTS.read_text(encoding="utf-8")
if "End of the Matrix" in achievements:
    achievements = replace_once(
        achievements,
        'new AchievementDefinition("SOVEREIGN", "End of the Matrix", "Complete the final campaign stage.")',
        'new AchievementDefinition("SOVEREIGN", "Хранители Ядра", "Пройдите главу «Хранители Ядра».")',
        "sovereign achievement",
    )
    ACHIEVEMENTS.write_text(achievements, encoding="utf-8")
achievements = ACHIEVEMENTS.read_text(encoding="utf-8")
if "Battle-Hardened" in achievements:
    achievements = replace_once(
        achievements,
        'new AchievementDefinition("VETERAN", "Battle-Hardened", "Win 10 campaign battles.")',
        'new AchievementDefinition("VETERAN", "Закалённый в боях", "Одержите 10 побед в кампании.")',
        "veteran achievement",
    )
    ACHIEVEMENTS.write_text(achievements, encoding="utf-8")

localization = LOCALIZATION.read_text(encoding="utf-8")
if ('["OVERGROWN PATH"]="ЗАРОСШАЯ ТРОПА"' in localization
        or '["Rootsong"]="Песнь корней"' in localization
        or "Каменную эгиду" in localization
        or "КАМЕННАЯ ЭГИДА BRUM" in localization
        or "Матриц" in localization
        or '["Emerald Cloak"]="Изумрудный плащ"' in localization):
    for old, new in LOCALIZATION_REPLACEMENTS:
        if old in localization:
            localization = replace_once(localization, old, new, old)
    LOCALIZATION.write_text(localization, encoding="utf-8")
localization = LOCALIZATION.read_text(encoding="utf-8")
if "Каменную эгиду" in localization or "КАМЕННАЯ ЭГИДА" in localization:
    raise SystemExit("ApplyMatrixPresentation: leftover fantasy shield text remains")
if "Матриц" in localization:
    raise SystemExit("ApplyMatrixPresentation: leftover Matrix wording remains in localization")
if "Изумрудный плащ" in localization:
    raise SystemExit("ApplyMatrixPresentation: leftover fantasy cloak name remains")

collection = COLLECTION.read_text(encoding="utf-8")
if "ПРИЗЫВ И ЭХО" not in collection:
    raise SystemExit("ApplyMatrixPresentation: collection screen still uses old hero wording")
summon = SUMMON.read_text(encoding="utf-8")
if "Фракция:" in summon:
    summon = summon.replace("\\nФракция: \"+GlikaRussianLocalization.Translate(creature.faction)+\"   Класс: \"",
                            "\\nКласс: \"")
    SUMMON.write_text(summon, encoding="utf-8")
if "Фракция:" in SUMMON.read_text(encoding="utf-8"):
    raise SystemExit("ApplyMatrixPresentation: fantasy faction label remains on the summon card")
summon = SUMMON.read_text(encoding="utf-8")
if "Класс:" in summon:
    summon = summon.replace(
        '\\nКласс: "+GlikaRussianLocalization.Translate(creature.@class)+',
        '\\nРоль: "+TzRoleName(creature.@class)+',
    )
    if "TzRoleName(" not in summon:
        helper = '''
        private static string TzRoleName(string classId)
        {
            if (classId == "Defender") return "Защита";
            if (classId == "Healer") return "Поддержка";
            if (classId == "Commander") return "Контроль";
            return "Атака";
        }

'''
        needle = "        public static string[] GetCatalogCreatureIds()"
        if needle not in summon:
            raise SystemExit("ApplyMatrixPresentation: summon catalog helper is missing")
        summon = summon.replace(needle, helper + needle, 1)
    SUMMON.write_text(summon, encoding="utf-8")
if "Класс:" in SUMMON.read_text(encoding="utf-8"):
    raise SystemExit("ApplyMatrixPresentation: summon card still shows class instead of TZ role")
summon = SUMMON.read_text(encoding="utf-8")
if "TzRoleName(" in summon and "private static string TzRoleName(" not in summon:
    helper = '''
        private static string TzRoleName(string classId)
        {
            if (classId == "Defender") return "Защита";
            if (classId == "Healer") return "Поддержка";
            if (classId == "Commander") return "Контроль";
            return "Атака";
        }

'''
    needle = "        public static string[] GetCatalogCreatureIds()"
    if needle not in summon:
        raise SystemExit("ApplyMatrixPresentation: summon catalog helper is missing")
    SUMMON.write_text(summon.replace(needle, helper + needle, 1), encoding="utf-8")
battle = BATTLE.read_text(encoding="utf-8")
if 'ПРИЗЫВ И ГЕРОИ' in battle:
    battle = battle.replace('ПРИЗЫВ И ГЕРОИ', 'ПРИЗЫВ И ЭХО')
if "ACHIEVEMENTS  //  MATRIX LEGACY" in battle:
    battle = battle.replace("ACHIEVEMENTS  //  MATRIX LEGACY", "ДОСТИЖЕНИЯ  //  КОД РЕАЛЬНОСТИ")
BATTLE.write_text(battle, encoding="utf-8")

catalog_text = CATALOG.read_text(encoding="utf-8")
for marker in FANTASY_MARKERS:
    if marker in catalog_text:
        raise SystemExit("ApplyMatrixPresentation: fantasy stage title remains: " + marker)
print("Installed GLIKA MATRIX campaign titles and removed fantasy stage presentation.")
import runpy
battle_now = BATTLE.read_text(encoding="utf-8")
if "UltimateCooldown" in battle_now:
    runpy.run_path(str(PATCH / "ApplySignatureEffects.py"), run_name="__main__")
    runpy.run_path(str(PATCH / "ApplyTzValidator.py"), run_name="__main__")
    runpy.run_path(str(PATCH / "ApplyTzFirstRelease.py"), run_name="__main__")
    runpy.run_path(str(PATCH / "ApplyAndroidUpdateFix.py"), run_name="__main__")
    runpy.run_path(str(PATCH / "ApplyTzGridCampaign.py"), run_name="__main__")
