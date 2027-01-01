using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.UI;

namespace Glika.Summoners
{
    public static class GlikaRussianLocalization
    {
        private static readonly Dictionary<string,string> Phrases =
            new Dictionary<string,string>(StringComparer.OrdinalIgnoreCase)
        {
            ["START BATTLE"]="НАЧАТЬ БОЙ",
            ["EQUIPMENT SHOP"]="МАГАЗИН СНАРЯЖЕНИЯ",
            ["GUARDIAN CODEX"]="КОДЕКС ХРАНИТЕЛЕЙ",
            ["CLOSE CODEX"]="ЗАКРЫТЬ КОДЕКС",
            ["CLOSE SHOP"]="ЗАКРЫТЬ МАГАЗИН",
            ["NEXT STAGE"]="СЛЕДУЮЩИЙ ЭТАП",
            ["RETURN TO CAMPAIGN"]="В КАМПАНИЮ",
            ["PAUSE"]="ПАУЗА",
            ["RESUME"]="ПРОДОЛЖИТЬ",
            ["ATTACK"]="АТАКА",
            ["SKILL"]="УМЕНИЕ",
            ["DEFEND"]="ЗАЩИТА",
            ["VICTORY"]="ПОБЕДА",
            ["DEFEAT"]="ПОРАЖЕНИЕ",
            ["RETRY"]="ПОВТОРИТЬ",
            ["BATTLE COMPLETE"]="БОЙ ЗАВЕРШЁН",
            ["CAMPAIGN"]="КАМПАНИЯ",
            ["CHOOSE A CAMPAIGN STAGE TO BEGIN THE SUMMONING."]="ВЫБЕРИТЕ ЭТАП КАМПАНИИ, ЧТОБЫ НАЧАТЬ ПРИЗЫВ.",
            ["TAP AN ENEMY TO SELECT A TARGET. ATTACK, USE YOUR SIGNATURE SKILL OR DEFEND."]="КОСНИТЕСЬ ПРОТИВНИКА, ЧТОБЫ ВЫБРАТЬ ЦЕЛЬ. АТАКУЙТЕ, ПРИМЕНИТЕ ОСОБОЕ УМЕНИЕ ИЛИ ЗАЩИЩАЙТЕСЬ.",
            ["GLIKA  //  SUMMONERS"]="GLIKA  //  ПРИЗЫВАТЕЛИ",
            ["GLIKA  //  PAUSED"]="GLIKA  //  ПАУЗА",
            ["FIRST SIGNAL"]="ПЕРВЫЙ СИГНАЛ",
            ["OVERGROWN PATH"]="ЗАРОСШАЯ ТРОПА",
            ["BROKEN STONES"]="РАЗБИТЫЕ КАМНИ",
            ["COLD FRONT"]="ХОЛОДНЫЙ ФРОНТ",
            ["DEEPWOOD ECHO"]="ЭХО ГЛУБОКОГО ЛЕСА",
            ["STONEWAKE"]="КАМЕННОЕ ПРОБУЖДЕНИЕ",
            ["SHATTERED FROST"]="РАСКОЛОТЫЙ ЛЁД",
            ["STORM CROSSING"]="ПЕРЕПРАВА БУРИ",
            ["VOLTAGE FIELD"]="ПОЛЕ НАПРЯЖЕНИЯ",
            ["ANCIENT GUARDIANS"]="ДРЕВНИЕ ХРАНИТЕЛИ",
            ["LAST STAND"]="ПОСЛЕДНИЙ РУБЕЖ",
            ["FROZEN RUINS"]="ЗАМЁРЗШИЕ РУИНЫ",
            ["THE MATRIX SOVEREIGN"]="ВЛАДЫКА МАТРИЦЫ",
            ["CINDER ALPHA"]="ПЕПЕЛЬНЫЙ АЛЬФА",
            ["MOSSHEART COLOSSUS"]="КОЛОСС МОХОВОГО СЕРДЦА",
            ["MATRIX SOVEREIGN"]="ВЛАДЫКА МАТРИЦЫ",
            ["FIRST CLEAR"]="ПЕРВОЕ ПРОХОЖДЕНИЕ",
            ["REPLAY CLEAR"]="ПОВТОРНОЕ ПРОХОЖДЕНИЕ",
            ["FIRST CLEAR REWARD:"]="НАГРАДА ЗА ПЕРВОЕ ПРОХОЖДЕНИЕ:",
            ["REPLAY: FIRST-CLEAR REWARD ALREADY CLAIMED"]="ПОВТОР: НАГРАДА ЗА ПЕРВОЕ ПРОХОЖДЕНИЕ УЖЕ ПОЛУЧЕНА",
            ["NO CAMPAIGN STAGE SELECTED"]="ЭТАП КАМПАНИИ НЕ ВЫБРАН",
            ["ACHIEVEMENTS  //  MATRIX LEGACY"]="ДОСТИЖЕНИЯ  //  НАСЛЕДИЕ МАТРИЦЫ",
            ["YOUR SUMMONED TEAM  //  LEVELS • STATS • EQUIPMENT"]="ВАША КОМАНДА  //  УРОВНИ • ХАРАКТЕРИСТИКИ • СНАРЯЖЕНИЕ",
            ["GLIKA GUARDIAN CODEX"]="КОДЕКС ХРАНИТЕЛЕЙ GLIKA",
            ["REPLAY STAGE"]="ПОВТОРИТЬ ЭТАП",
            ["REPLAY FINAL"]="ПОВТОРИТЬ ФИНАЛ",
            ["INFERNO CLAW"]="АДСКИЙ КОГОТЬ",
            ["VERDANT RENEWAL"]="ЖИВОЕ ВОЗРОЖДЕНИЕ",
            ["STONE AEGIS"]="КАМЕННАЯ ЭГИДА",
            ["GLACIAL LOCK"]="ЛЕДЯНАЯ ОКОВА",
            ["CHAIN LIGHTNING"]="ЦЕПНАЯ МОЛНИЯ",
            ["Ashes of the Alpha"]="Пепел Альфы",
            ["Heart of Deepwood"]="Сердце Глубоколесья",
            ["End of the Matrix"]="Конец Матрицы",
            ["Battle-Hardened"]="Закалённый в боях",
            ["Fully Equipped"]="Полное снаряжение",
            ["Guardian Ascension"]="Вознесение хранителя",
            ["Complete stage 1."]="Пройдите первый этап.",
            ["Defeat Cinder Alpha."]="Победите Пепельного Альфу.",
            ["Defeat the Mossheart Colossus."]="Победите Колосса Мохового Сердца.",
            ["Complete the final campaign stage."]="Завершите последний этап кампании.",
            ["Win 10 campaign battles."]="Одержите 10 побед в кампании.",
            ["Equip all five guardians."]="Экипируйте всех пятерых хранителей.",
            ["Raise any guardian to level 5."]="Повысьте уровень любого хранителя до пятого.",
            ["Matrix Core"]="Ядро Матрицы",
            ["Compact energy heart."]="Компактное энергетическое ядро.",
            ["Emerald Cloak"]="Изумрудный плащ",
            ["Living defensive weave."]="Живое защитное плетение.",
            ["Volt Talisman"]="Талисман Вольта",
            ["Charged speed focus."]="Заряженный ускоритель.",
            ["Titan Plate"]="Плита титана",
            ["Heavy ancient armour."]="Тяжёлая древняя броня.",
            ["Ignis Sigil"]="Печать Игниса",
            ["Blazing attack amplifier."]="Усилитель огненной атаки.",
            ["PROGRESS SAVE FAILED — stage rewards were not committed."]="ОШИБКА СОХРАНЕНИЯ — награды этапа не были записаны.",
            ["REPLAY CLEAR — FIRST-CLEAR REWARDS ALREADY CLAIMED."]="ПОВТОРНОЕ ПРОХОЖДЕНИЕ — награда за первое прохождение уже получена.",
            ["BRUM'S STONE AEGIS IS AT MAXIMUM CAPACITY ("]="КАМЕННАЯ ЭГИДА BRUM ДОСТИГЛА ПРЕДЕЛЬНОЙ ЁМКОСТИ (",
            ["[UNLOCKED] "]="[ОТКРЫТО] ",
            ["[LOCKED] "]="[ЗАКРЫТО] ",
            ["SUMMONER LEVEL UP!  LV."]="ПОВЫШЕНИЕ УРОВНЯ ПРИЗЫВАТЕЛЯ! УР.",
            [" LEVEL UP!  LV."]=" ПОВЫШЕНИЕ УРОВНЯ! УР.",
            ["VICTORY  //  "]="ПОБЕДА  //  ",
            ["FIRST CLEAR — "]="ПЕРВОЕ ПРОХОЖДЕНИЕ — ",
            [" GOLD, "]=" ЗОЛОТА, ",
            [" XP. LEVEL "]=" ОПЫТА. УРОВЕНЬ ",
            ["GUARDIAN: "]="ХРАНИТЕЛЬ: ",
            ["  (CHANGE)"]="  (СМЕНИТЬ)",
            ["  //  EQUIPPED"]="  //  ЭКИПИРОВАНО",
            ["  //  IN USE: "]="  //  ИСПОЛЬЗУЕТСЯ: ",
            ["  //  OWNED"]="  //  В НАЛИЧИИ",
            ["PURCHASED "]="КУПЛЕНО ",
            [". EQUIP IT TO "]=". ЭКИПИРУЙТЕ НА ",
            ["EQUIPPED TO "]="ЭКИПИРОВАНО НА ",
            ["EQUIP "]="ЭКИПИРОВАТЬ ",
            ["BUY "]="КУПИТЬ ",
            ["   ATK "]="   АТК ",
            ["   DEF "]="   ЗАЩ ",
            ["   SPD "]="   СКР. ",
            ["  ATK "]="  АТК ",
            ["  DEF "]="  ЗАЩ ",
            ["  SPD "]="  СКР. ",
            ["  GEAR: "]="  СНАРЯЖЕНИЕ: ",
            ["ENTERING "]="ВХОД: ",
            ["   //   BOSS ENCOUNTER: "]="   //   БОСС: ",
            ["FIRST CLEAR REWARD: "]="НАГРАДА ЗА ПЕРВОЕ ПРОХОЖДЕНИЕ: ",
            [" GOLD  •  "]=" ЗОЛОТА  •  ",
            ["  //  STAGE "]="  //  ЭТАП ",
            ["  /  STAGE "]="  /  ЭТАП ",
            ["GLIKA  //  SUMMONERS     "]="GLIKA  //  ПРИЗЫВАТЕЛИ     ",
            ["EMPTY"]="ПУСТО",
            ["PURCHASED"]="КУПЛЕНО",
            ["EQUIP"]="ЭКИПИРОВАТЬ",
            ["BUY"]="КУПИТЬ",
            ["EQUIPPED"]="ЭКИПИРОВАНО",
            ["OWNED"]="В НАЛИЧИИ",
            ["NOT ENOUGH GOLD FOR "]="НЕДОСТАТОЧНО ЗОЛОТА ДЛЯ ПОКУПКИ ",
            ["COULD NOT EQUIP "]="НЕ УДАЛОСЬ ЭКИПИРОВАТЬ ",
            ["EQUIP IT TO "]="ЭКИПИРУЙТЕ ЕГО НА ",
            ["Target selected: "]="Выбрана цель: ",
            [" suffers "]=" получает ",
            [" burn damage."]=" урона от горения.",
            [" loses its turn."]=" пропускает ход.",
            [" is charging "]=" готовит ",
            [". BRACE FOR IMPACT!"]=" . ГОТОВЬТЕСЬ К УДАРУ!",
            [" uses ROOT MEND: "]=" применяет «Лечение корнями»: ",
            [" recovers "]=" восстанавливает ",
            [" HP."]=" ед. здоровья.",
            [" raises STONE WALL: +"]=" возводит «Каменную стену»: +",
            [" shield."]=" ед. щита.",
            [" uses FROST BIND: "]=" применяет «Ледяные оковы»: ",
            [" will lose its next turn."]=" пропустит следующий ход.",
            [" uses STATIC BURST: "]=" применяет «Статический разряд»: ",
            [" is stunned."]=" оглушён.",
            [" enters PHASE TWO! Its attack power rises."]=" переходит во вторую фазу! Его сила атаки возрастает.",
            [" casts ANCIENT REGENERATION!"]=" применяет «Древнее восстановление»!",
            [" unleashes MATRIX PULSE!"]=" высвобождает «Импульс Матрицы»!",
            [" unleashes INFERNO WAVE!"]=" обрушивает «Волну Инферно»!",
            ["Skill recharging: "]="Перезарядка умения: ",
            [" turns."]=" ход.",
            [" braces behind an energy guard."]=" укрывается за энергетическим щитом.",
            [" restores "]=" восстанавливает ",
            [" calls VERDANT RENEWAL. "]=" призывает «Живое возрождение». ",
            [" raises STONE AEGIS: +"]=" поднимает «Каменную эгиду»: +",
            [" shield ("]=" щита (",
            [" is burning for 3 turns."]=" горит ещё 3 хода.",
            [" chains lightning into"]=" направляет цепную молнию в ",
            [" resists repeated control and keeps its turn."]=" сопротивляется повторному контролю и сохраняет ход.",
            [" is frozen for one turn."]=" заморожен на один ход.",
            [" is stunned for one turn."]=" оглушён на один ход.",
            ["  //  ELEMENTAL ADVANTAGE!"]="  //  СТИХИЙНОЕ ПРЕИМУЩЕСТВО!",
            ["  //  RESISTED"]="  //  СОПРОТИВЛЕНИЕ",
            ["Floating Recovery"]="Восстановление",
            ["Floating Damage"]="Урон",
            ["Chest"]="Грудь",
            ["Torso"]="Торс",
            ["Head"]="Голова",
            ["Shoulder_L"]="Левое плечо",
            ["Shoulder_R"]="Правое плечо",
            ["Elemental Impact"]="Стихийный удар",
            ["Summoner Rune"]="Руна призывателя",
            ["Corruption Rune"]="Руна порчи",
            ["Frozen Crystal Spire"]="Шпиль ледяного кристалла",
            ["Ancient Deepwood Tree"]="Древо Глубоколесья",
            ["Deepwood Canopy"]="Кроны Глубоколесья",
            ["Emerald Valley Monolith"]="Монолит Изумрудной долины",
            ["Emerald Key Light"]="Свет изумрудного ключа",
            ["Frozen Ruins Battlefield"]="Поле боя «Замёрзшие руины»",
            ["Deepwood Battlefield"]="Поле боя «Глубоколесье»",
            ["Emerald Battlefield"]="Изумрудное поле боя",
            ["VERDANT RENEWAL IS UNNECESSARY — ALL LIVING GUARDIANS ARE AT FULL HEALTH."]="ВОЗРОЖДЕНИЕ ЛЕСА НЕ ТРЕБУЕТСЯ — ЗДОРОВЬЕ ВСЕХ ЖИВЫХ ХРАНИТЕЛЕЙ ВОССТАНОВЛЕНО.",
            ["BOSS ENCOUNTER: "]="БОСС: ",
            ["INFERNO WAVE"]="ВОЛНА ИНФЕРНО",
            ["ANCIENT REGENERATION"]="ДРЕВНЕЕ ВОССТАНОВЛЕНИЕ",
            ["MATRIX PULSE"]="ИМПУЛЬС МАТРИЦЫ",
            ["ROOT MEND"]="ЛЕЧЕНИЕ КОРНЯМИ",
            ["STONE WALL"]="КАМЕННАЯ СТЕНА",
            ["FROST BIND"]="ЛЕДЯНЫЕ ОКОВЫ",
            ["STATIC BURST"]="СТАТИЧЕСКИЙ РАЗРЯД",
            ["ELEMENTAL ADVANTAGE"]="СТИХИЙНОЕ ПРЕИМУЩЕСТВО",
            ["FIRE"]="ОГОНЬ",
            ["EARTH"]="ЗЕМЛЯ",
            ["WATER"]="ВОДА",
            ["AIR"]="ВОЗДУХ",
            ["HP "]="ЗДР ",
            ["ATK "]="АТК ",
            ["DEF "]="ЗАЩ ",
            ["BLOCK"]="БЛОК",
            ["LV."]="УР.",
            ["IN USE: "]="ИСПОЛЬЗУЕТСЯ: ",
            ["CHANGE"]="СМЕНИТЬ",
            ["IGNIS"]="Игнис",
            ["SHIP"]="Шип",
            ["BRUM"]="Брум",
            ["FROST"]="Фрост",
            ["VOLT"]="Вольт",
            ["CINDER"]="Пепел",
            ["MOSS"]="Мох",
            ["BASALT"]="Базальт",
            ["GLACIER"]="Ледник",
            ["SPARK"]="Искра",
            ["Alden"]="Алден",
            ["Mira"]="Мира",
            ["Tarin"]="Тарин",
            ["Brann"]="Бранн",
            ["Elowen"]="Эловен",
            ["Rusk"]="Раск",
            ["Ketta"]="Кетта",
            ["Mosskin"]="Моховик",
            ["Dorn"]="Дорн",
            ["Pella"]="Пелла",
            ["Iven"]="Айвен",
            ["Seli"]="Сели",
            ["Nox"]="Нокс",
            ["Vey"]="Вей",
            ["Orrin"]="Оррин",
            ["Serah"]="Серра",
            ["Fenra"]="Фенра",
            ["Korr"]="Корр",
            ["Lysette"]="Лизетта",
            ["Varka"]="Варка",
            ["Toma"]="Тома",
            ["Asha"]="Аша",
            ["Rell"]="Релл",
            ["Maelis"]="Маэлис",
            ["Thornak"]="Торнак",
            ["Zerik"]="Зерик",
            ["Oria"]="Ория",
            ["Vaeloria"]="Вэлория",
            ["Draegor"]="Дрейгор",
            ["Aureth"]="Аурет",
            ["LVL "]="УР. ",
            [" XP"]=" ОПЫТА",
            ["Ally selected: "]="Выбран союзник: ",
            [" uses "]=" применяет ",
            [" gains "]=" получает ",
            [" and cleanses "]=" и очищает ",
            [" — COOLDOWN: "]=" — ПЕРЕЗАРЯДКА: ",
            [" — ALL ALLIES ARE HEALTHY."]=" — все союзники здоровы.",
            [" — SHIELD IS ALREADY FULL."]=" — щит уже полон.",
            [" is unnecessary — all living allies are at full health."]=" не нужно: все союзники здоровы.",
            ["'s shield is already at maximum capacity ("]=": щит уже максимальный (",
            [" has no negative effects to remove from "]=" : нечего снимать с ",
            [" ATK for "]=" к атаке на ",
            [" SHIELD"]=" ЩИТА",
            [" HP"]=" ЗДР",
            [" — UNSUPPORTED TARGET RULE: "]=" — цель не поддерживается: ",
            [" — UNSUPPORTED SKILL EFFECT: "]=" — умение не поддерживается: ",
            ["Common"]="Обычный",
            ["Uncommon"]="Необычный",
            ["Rare"]="Редкий",
            ["Epic"]="Эпический",
            ["Legendary"]="Легендарный",
            ["Defender"]="Защитник",
            ["Warrior"]="Воин",
            ["Ranger"]="Стрелок",
            ["Mage"]="Маг",
            ["Healer"]="Целитель",
            ["Assassin"]="Убийца",
            ["Summoner"]="Призыватель",
            ["Commander"]="Командир",
            ["Crownward"]="Стражи короны",
            ["Wildborn"]="Дети леса",
            ["Stoneforged"]="Каменные кузнецы",
            ["Arcanum"]="Арканум",
            ["Umbral"]="Сумрачные",
            ["Damage"]="Урон",
            ["Heal"]="Лечение",
            ["Buff"]="Усиление",
            ["ApplyBurn"]="Поджог",
            ["Freeze"]="Заморозка",
            ["Stun"]="Оглушение",
            ["Shield"]="Щит",
            ["EnemySingle"]="один противник",
            ["AllyLowestHpRatio"]="самый раненый союзник",
            ["SelfOrAlly"]="себя или союзника",
            ["Squire's Cut"]="Удар оруженосца",
            ["Field Remedy"]="Полевое лечение",
            ["Quick Bolt"]="Быстрый разряд",
            ["Brace"]="Стойка",
            ["Rootsong"]="Песнь корней",
            ["Rime Fang"]="Ледяной клык",
            ["Thorn Shot"]="Горящий шип",
            ["Sprout Wisp"]="Дух ростка",
            ["Granite Guard"]="Гранитная защита",
            ["Hammer Arc"]="Дуга молота",
            ["Frost Spark"]="Морозная искра",
            ["Rallying Sign"]="Боевой знак",
            ["Shadow Nick"]="Теневой порез",
            ["Static Hex"]="Грозовая порча",
            ["Dusk Ward"]="Сумеречный оберег",
            ["Banner of Dawn"]="Знамя рассвета",
            ["Briar Volley"]="Залп шипов",
            ["Faultline"]="Разлом",
            ["Glass Comet"]="Стеклянная комета",
            ["Night Circuit"]="Ночной контур",
            ["Oathwall"]="Стена клятвы",
            ["Ember Balm"]="Тёплый бальзам",
            ["Twin Wisps"]="Два духа",
            ["Winter Grace"]="Милость зимы",
            ["Ancient Bark"]="Древняя кора",
            ["Cinder Veil"]="Пепельная завеса",
            ["Storm Prism"]="Грозовая призма",
            ["Astral Familiar"]="Звёздный спутник",
            ["Citadel March"]="Марш цитадели",
            ["Solar Verdict"]="Приговор солнца",
            ["Flame Burst"]="Вспышка пламени",
            ["Absolute Zero"]="Абсолютный ноль",
            ["Overload"]="Перегрузка",
            ["STARTER REWARD: "]="СТАРТОВАЯ НАГРАДА: ",
            [" JOINED YOUR COLLECTION."] =" вступает в вашу коллекцию.",
            ["ABILITY REJECTED: "]="УМЕНИЕ ОТКЛОНЕНО: ",
            ["invalid legacy signature mapping"]="неверная привязка умения",
            ["RUNE DROP: "]="ПОЛУЧЕНА РУНА: ",
            ["SUMMON SCROLL REWARD SAVE FAILED."]="НЕ УДАЛОСЬ СОХРАНИТЬ НАГРАДУ СВИТКОМ.",
        };

        // These are UI labels with explicit separators, not arbitrary word substitutions.
        private static readonly string[,] Labels =
        {
            {"BOSS ENCOUNTER: ", "БОСС: "}, {"GUARDIAN: ", "ХРАНИТЕЛЬ: "},
            {"ENTERING ", "ВХОД: "}, {"  GEAR: ", "  СНАРЯЖЕНИЕ: "},
            {"ROUND ", "РАУНД "}, {"CHAPTER ", "ГЛАВА "}, {"STAGE ", "ЭТАП "},
            {"CLEARED", "ПРОЙДЕНО"}, {" LVL ", " УР. "}, {" LVL", " УР."},
            {" GOLD ", " ЗОЛОТО "}, {" XP ", " ОПЫТ "}, {"TARGET: ", "ЦЕЛЬ: "},
            {" SPD ", " СКР. "}, {"SHIELD ", "ЩИТ "}, {"BURN ", "ГОРЕНИЕ "},
            {"FROZEN ", "ЗАМОРОЖЕН "}, {"STUN ", "ОГЛУШЁН "}, {"GUARD", "ЗАЩИТА"},
            {"NORMAL", "ОБЫЧНОЕ СОСТОЯНИЕ"}, {"READY", "ГОТОВ"}, {" CD ", " ПЕРЕЗАРЯДКА "}
        };

        public static string Translate(string value)
        {
            if (string.IsNullOrEmpty(value)) return value;
            if (Phrases.TryGetValue(value, out var exact)) return exact;

            // Longest phrases first: EQUIPPED must be processed before EQUIP.
            var keys = new List<string>(Phrases.Keys);
            keys.Sort((left, right) => right.Length.CompareTo(left.Length));
            string result = value;
            foreach (var key in keys)
                if (key.Length > 2)
                    result = ReplaceBoundedIgnoreCase(result, key, Phrases[key]);

            for (int i = 0; i < Labels.GetLength(0); i++)
                result = ReplaceBoundedIgnoreCase(result, Labels[i,0], Labels[i,1]);
            return result;
        }

        private static string ReplaceBoundedIgnoreCase(string source, string oldValue, string newValue)
        {
            int index = 0;
            while ((index = source.IndexOf(oldValue, index, StringComparison.OrdinalIgnoreCase)) >= 0)
            {
                int end = index + oldValue.Length;
                bool leftBoundary = index == 0 || !char.IsLetterOrDigit(oldValue[0]) ||
                    !char.IsLetterOrDigit(source[index - 1]);
                bool rightBoundary = end >= source.Length || !char.IsLetterOrDigit(oldValue[oldValue.Length - 1]) ||
                    !char.IsLetterOrDigit(source[end]);
                if (leftBoundary && rightBoundary)
                {
                    source = source.Substring(0,index) + newValue + source.Substring(end);
                    index += newValue.Length;
                }
                else index = end;
            }
            return source;
        }

        private static string ReplaceIgnoreCase(string source, string oldValue, string newValue)
        {
            int index = 0;
            while ((index = source.IndexOf(oldValue, index, StringComparison.OrdinalIgnoreCase)) >= 0)
            {
                source = source.Substring(0,index) + newValue + source.Substring(index + oldValue.Length);
                index += newValue.Length;
            }
            return source;
        }
    }

    public sealed class GlikaRussianLocalizationInstaller : MonoBehaviour
    {
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        private static void Install()
        {
            SceneManager.sceneLoaded -= OnSceneLoaded;
            SceneManager.sceneLoaded += OnSceneLoaded;
            TranslateScene();
        }
        private static void OnSceneLoaded(Scene scene, LoadSceneMode mode) { TranslateScene(); }
        private static void TranslateScene()
        {
            // One scan per scene. Runtime-generated text is translated at its assignment site.
            var ui = FindObjectsByType<Text>(FindObjectsInactive.Include, FindObjectsSortMode.None);
            for (int i = 0; i < ui.Length; i++)
                if (ui[i] != null) ui[i].text = GlikaRussianLocalization.Translate(ui[i].text);
            var meshes = FindObjectsByType<TextMesh>(FindObjectsInactive.Include, FindObjectsSortMode.None);
            for (int i = 0; i < meshes.Length; i++)
                if (meshes[i] != null) meshes[i].text = GlikaRussianLocalization.Translate(meshes[i].text);
        }
    }
}