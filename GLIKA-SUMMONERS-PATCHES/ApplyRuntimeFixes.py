#!/usr/bin/env python3
from pathlib import Path

root = Path("GLIKA-SUMMONERS-UNITY")
battle = root / "Assets/_Project/Scripts/Battle/BattlePrototype.cs"
s = battle.read_text(encoding="utf-8")
old = """            battleStarted = false;
            if (previousStageButton != null) previousStageButton.gameObject.SetActive(true);"""
new = """            battleStarted = false;
            // Combat actions are shown only inside an active battle.
            if (attackButton != null) attackButton.gameObject.SetActive(false);
            if (skillButton != null) skillButton.gameObject.SetActive(false);
            if (defendButton != null) defendButton.gameObject.SetActive(false);
            if (previousStageButton != null) previousStageButton.gameObject.SetActive(true);"""
assert old in s
s = s.replace(old, new, 1)
old = """            if (startStageButton != null) startStageButton.gameObject.SetActive(false);
            BuildCombatants();"""
new = """            if (startStageButton != null) startStageButton.gameObject.SetActive(false);
            if (attackButton != null) attackButton.gameObject.SetActive(true);
            if (skillButton != null) skillButton.gameObject.SetActive(true);
            if (defendButton != null) defendButton.gameObject.SetActive(true);
            BuildCombatants();"""
assert old in s
battle.write_text(s.replace(old, new, 1), encoding="utf-8")

# Replace all runtime-created shader/material instances with two retained URP resources.
guardian = root / "Assets/_Project/Scripts/Battle/GuardianVisualFactory.cs"
g = guardian.read_text(encoding="utf-8")
old = """            var shader = Shader.Find("Universal Render Pipeline/Lit") ?? Shader.Find("Standard") ?? Shader.Find("Unlit/Color");
            if (renderer != null && shader != null)
            {
                var material = new Material(shader);
                material.color = color;
                if (material.HasProperty("_Metallic"))
                    material.SetFloat("_Metallic", name.Contains("Armor") || name.Contains("Crown") ? .38f : .12f);
                if (material.HasProperty("_Smoothness"))
                    material.SetFloat("_Smoothness", name.Contains("Crystal") || name.Contains("Core") || name.Contains("Glow") ? .82f : .48f);
                bool emissive = name.Contains("Glow") || name.Contains("Core") ||
                    name.Contains("Crystal") || name.Contains("Flame") || name.Contains("Bolt") ||
                    name.Contains("Spine") || name.Contains("Beacon") || name.Contains("Rune");
                if (emissive && material.HasProperty("_EmissionColor"))
                {
                    material.EnableKeyword("_EMISSION");
                    material.SetColor("_EmissionColor", color * (name.Contains("Glow") || name.Contains("Core") ? 1.35f : .42f));
                }
                renderer.material = material;
                renderer.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.On;
                renderer.receiveShadows = true;
            }"""
new = """            if (renderer != null)
            {
                var material = Resources.Load<Material>("GLIKA_RuntimeLit");
                if (material == null)
                {
                    Debug.LogError("[GLIKA] Required Resources/GLIKA_RuntimeLit.mat is missing; renderer disabled to prevent pink materials.");
                    renderer.enabled = false;
                    return part;
                }
                renderer.sharedMaterial = material;
                var block = new MaterialPropertyBlock();
                renderer.GetPropertyBlock(block);
                block.SetColor("_BaseColor", color);
                block.SetColor("_Color", color);
                bool emissive = name.Contains("Glow") || name.Contains("Core") ||
                    name.Contains("Crystal") || name.Contains("Flame") || name.Contains("Bolt") ||
                    name.Contains("Spine") || name.Contains("Beacon") || name.Contains("Rune");
                block.SetColor("_EmissionColor", emissive ? color * (name.Contains("Glow") || name.Contains("Core") ? 1.35f : .42f) : Color.black);
                renderer.SetPropertyBlock(block);
                renderer.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.On;
                renderer.receiveShadows = true;
            }"""
assert old in g, "Guardian material block not found"
guardian.write_text(g.replace(old, new, 1), encoding="utf-8")

old = """            var shader = Shader.Find("Universal Render Pipeline/Unlit") ?? Shader.Find("Unlit/Color") ?? Shader.Find("Standard");
            if (shader != null)
            {
                renderer.material = new Material(shader);
                renderer.material.color = color;
            }"""
new = """            var material = Resources.Load<Material>("GLIKA_RuntimeUnlit");
            if (material == null)
            {
                Debug.LogError("[GLIKA] Required Resources/GLIKA_RuntimeUnlit.mat is missing; impact effect skipped.");
                Destroy(effect);
                yield break;
            }
            renderer.sharedMaterial = material;
            var impactBlock = new MaterialPropertyBlock();
            impactBlock.SetColor("_BaseColor", color);
            impactBlock.SetColor("_Color", color);
            renderer.SetPropertyBlock(impactBlock);"""
assert old in s, "Impact material block not found"
s = s.replace(old, new, 1)

old = """            var shader=Shader.Find("Universal Render Pipeline/Lit")??Shader.Find("Standard")??Shader.Find("Unlit/Color");
            if(shader!=null)
            {
                var material=new Material(shader);
                material.color=color;
                if(material.HasProperty("_Metallic")) material.SetFloat("_Metallic",.22f);
                if(material.HasProperty("_Smoothness")) material.SetFloat("_Smoothness",.68f);
                if(color.maxColorComponent>.55f && material.HasProperty("_EmissionColor"))
                {
                    material.EnableKeyword("_EMISSION");
                    material.SetColor("_EmissionColor",color*.28f);
                }
                renderer.material=material;
                renderer.shadowCastingMode=UnityEngine.Rendering.ShadowCastingMode.On;
                renderer.receiveShadows=true;
            }"""
new = """            var material=Resources.Load<Material>("GLIKA_RuntimeLit");
            if(material==null)
            {
                Debug.LogError("[GLIKA] Required Resources/GLIKA_RuntimeLit.mat is missing; renderer disabled to prevent pink materials.");
                renderer.enabled=false;
                return;
            }
            renderer.sharedMaterial=material;
            var block=new MaterialPropertyBlock();
            block.SetColor("_BaseColor",color);
            block.SetColor("_Color",color);
            block.SetColor("_EmissionColor",color.maxColorComponent>.55f?color*.28f:Color.black);
            renderer.SetPropertyBlock(block);
            renderer.shadowCastingMode=UnityEngine.Rendering.ShadowCastingMode.On;
            renderer.receiveShadows=true;"""
assert old in s, "Battle SetMaterial block not found"
s = s.replace(old, new, 1)
# Update health-bar colors through MaterialPropertyBlock instead of Renderer.material instances.
old = """            var renderer=bar.GetComponent<Renderer>();
            if(renderer!=null)
            {
                if(unit.IsAlly)
                    renderer.material.color=ratio>.5f?new Color(.12f,.9f,.38f):ratio>.25f?new Color(1f,.65f,.1f):new Color(1f,.2f,.15f);
                else
                    renderer.material.color=ratio>.5f?new Color(.92f,.16f,.2f):ratio>.25f?new Color(1f,.48f,.12f):new Color(.48f,.035f,.055f);
            }"""
new = """            var renderer=bar.GetComponent<Renderer>();
            if(renderer!=null)
            {
                Color healthColor = unit.IsAlly
                    ? (ratio>.5f?new Color(.12f,.9f,.38f):ratio>.25f?new Color(1f,.65f,.1f):new Color(1f,.2f,.15f))
                    : (ratio>.5f?new Color(.92f,.16f,.2f):ratio>.25f?new Color(1f,.48f,.12f):new Color(.48f,.035f,.055f));
                var block = new MaterialPropertyBlock();
                renderer.GetPropertyBlock(block);
                block.SetColor("_BaseColor", healthColor);
                block.SetColor("_Color", healthColor);
                renderer.SetPropertyBlock(block);
            }"""
assert old in s, "Health bar material block not found"
s = s.replace(old, new, 1)
battle.write_text(s, encoding="utf-8")

# Create or refresh retained materials; never silently keep stale/bad material assets.
editor = root / "Assets/Editor/GlikaRuntimeShaderSetup.cs"
editor.write_text(r'''#if UNITY_EDITOR
using UnityEditor;
using UnityEditor.Build;
using UnityEngine;
using UnityEngine.Rendering;

namespace Glika.Summoners.Editor
{
    [InitializeOnLoad]
    internal static class GlikaRuntimeShaderSetup
    {
        private const string Folder = "Assets/Resources";

        static GlikaRuntimeShaderSetup()
        {
            EditorApplication.delayCall += TryEnsureAssets;
        }

        private static void TryEnsureAssets()
        {
            try { EnsureAssets(); }
            catch (System.Exception exception)
            {
                Debug.LogError("[GLIKA] Runtime material setup failed: " + exception);
            }
        }

        // Synchronous entry point used by the build method; no delayCall race.
        public static void EnsureAssets()
        {
            if (!AssetDatabase.IsValidFolder(Folder))
                AssetDatabase.CreateFolder("Assets", "Resources");

            EnsureMaterial("GLIKA_RuntimeLit", "Universal Render Pipeline/Lit", true);
            EnsureMaterial("GLIKA_RuntimeUnlit", "Universal Render Pipeline/Unlit", false);
            AssetDatabase.SaveAssets();
            AssetDatabase.Refresh();
            var graphicsAssets = AssetDatabase.LoadAllAssetsAtPath("ProjectSettings/GraphicsSettings.asset");
            if (graphicsAssets == null || graphicsAssets.Length == 0)
                throw new BuildFailedException("[GLIKA] Could not load ProjectSettings/GraphicsSettings.asset.");
            var graphicsObject = new SerializedObject(graphicsAssets[0]);
            var included = graphicsObject.FindProperty("m_AlwaysIncludedShaders");
            if (included == null || !included.isArray)
                throw new BuildFailedException("[GLIKA] m_AlwaysIncludedShaders is unavailable in GraphicsSettings.asset.");
            foreach (string shaderName in new[] { "Universal Render Pipeline/Lit", "Universal Render Pipeline/Unlit" })
            {
                var shader = Shader.Find(shaderName);
                if (shader == null) throw new BuildFailedException("[GLIKA] Required shader is unavailable: " + shaderName);
                bool present = false;
                for (int i = 0; i < included.arraySize; i++)
                    if (included.GetArrayElementAtIndex(i).objectReferenceValue == shader) { present = true; break; }
                if (!present)
                {
                    included.InsertArrayElementAtIndex(included.arraySize);
                    included.GetArrayElementAtIndex(included.arraySize - 1).objectReferenceValue = shader;
                }
            }
            graphicsObject.ApplyModifiedPropertiesWithoutUndo();
            AssetDatabase.SaveAssets();
        }

        private static void EnsureMaterial(string name, string shaderName, bool emission)
        {
            string path = Folder + "/" + name + ".mat";
            var shader = Shader.Find(shaderName);
            if (shader == null)
                throw new BuildFailedException("[GLIKA] Required URP shader not found: " + shaderName +
                    ". Verify URP package installation and render pipeline configuration.");

            var material = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (material == null)
            {
                material = new Material(shader);
                AssetDatabase.CreateAsset(material, path);
            }
            else if (material.shader != shader)
            {
                material.shader = shader;
                EditorUtility.SetDirty(material);
            }

            material.name = name;
            if (emission)
            {
                material.EnableKeyword("_EMISSION");
                material.SetColor("_EmissionColor", Color.white);
                material.SetFloat("_Metallic", .2f);
                material.SetFloat("_Smoothness", .6f);
            }
            EditorUtility.SetDirty(material);
            Debug.Log("[GLIKA] Verified runtime material " + path + " -> " + shaderName);
        }
    }
}
#endif
''', encoding="utf-8")


loc = root / "Assets/_Project/Scripts/UI/GlikaRussianLocalization.cs"
loc.parent.mkdir(parents=True, exist_ok=True)
loc.write_text("using System;\nusing System.Collections.Generic;\nusing UnityEngine;\nusing UnityEngine.SceneManagement;\nusing UnityEngine.UI;\n\nnamespace Glika.Summoners\n{\n    public static class GlikaRussianLocalization\n    {\n        private static readonly Dictionary<string,string> Phrases =\n            new Dictionary<string,string>(StringComparer.OrdinalIgnoreCase)\n        {\n            [\"START BATTLE\"]=\"НАЧАТЬ БОЙ\",\n            [\"EQUIPMENT SHOP\"]=\"МАГАЗИН СНАРЯЖЕНИЯ\",\n            [\"GUARDIAN CODEX\"]=\"КОДЕКС ХРАНИТЕЛЕЙ\",\n            [\"CLOSE CODEX\"]=\"ЗАКРЫТЬ КОДЕКС\",\n            [\"CLOSE SHOP\"]=\"ЗАКРЫТЬ МАГАЗИН\",\n            [\"NEXT STAGE\"]=\"СЛЕДУЮЩИЙ ЭТАП\",\n            [\"RETURN TO CAMPAIGN\"]=\"В КАМПАНИЮ\",\n            [\"PAUSE\"]=\"ПАУЗА\",\n            [\"RESUME\"]=\"ПРОДОЛЖИТЬ\",\n            [\"ATTACK\"]=\"АТАКА\",\n            [\"SKILL\"]=\"УМЕНИЕ\",\n            [\"DEFEND\"]=\"ЗАЩИТА\",\n            [\"VICTORY\"]=\"ПОБЕДА\",\n            [\"DEFEAT\"]=\"ПОРАЖЕНИЕ\",\n            [\"RETRY\"]=\"ПОВТОРИТЬ\",\n            [\"BATTLE COMPLETE\"]=\"БОЙ ЗАВЕРШЁН\",\n            [\"CAMPAIGN\"]=\"КАМПАНИЯ\",\n            [\"CHOOSE A CAMPAIGN STAGE TO BEGIN THE SUMMONING.\"]=\"ВЫБЕРИТЕ ЭТАП КАМПАНИИ, ЧТОБЫ НАЧАТЬ ПРИЗЫВ.\",\n            [\"TAP AN ENEMY TO SELECT A TARGET. ATTACK, USE YOUR SIGNATURE SKILL OR DEFEND.\"]=\"КОСНИТЕСЬ ПРОТИВНИКА, ЧТОБЫ ВЫБРАТЬ ЦЕЛЬ. АТАКУЙТЕ, ПРИМЕНИТЕ ОСОБОЕ УМЕНИЕ ИЛИ ЗАЩИЩАЙТЕСЬ.\",\n            [\"GLIKA  //  SUMMONERS\"]=\"GLIKA  //  ПРИЗЫВАТЕЛИ\",\n            [\"GLIKA  //  PAUSED\"]=\"GLIKA  //  ПАУЗА\",\n            [\"FIRST SIGNAL\"]=\"ПЕРВЫЙ СИГНАЛ\",\n            [\"OVERGROWN PATH\"]=\"ЗАРОСШАЯ ТРОПА\",\n            [\"BROKEN STONES\"]=\"РАЗБИТЫЕ КАМНИ\",\n            [\"COLD FRONT\"]=\"ХОЛОДНЫЙ ФРОНТ\",\n            [\"DEEPWOOD ECHO\"]=\"ЭХО ГЛУБОКОГО ЛЕСА\",\n            [\"STONEWAKE\"]=\"КАМЕННОЕ ПРОБУЖДЕНИЕ\",\n            [\"SHATTERED FROST\"]=\"РАСКОЛОТЫЙ ЛЁД\",\n            [\"STORM CROSSING\"]=\"ПЕРЕПРАВА БУРИ\",\n            [\"VOLTAGE FIELD\"]=\"ПОЛЕ НАПРЯЖЕНИЯ\",\n            [\"ANCIENT GUARDIANS\"]=\"ДРЕВНИЕ ХРАНИТЕЛИ\",\n            [\"LAST STAND\"]=\"ПОСЛЕДНИЙ РУБЕЖ\",\n            [\"FROZEN RUINS\"]=\"ЗАМЁРЗШИЕ РУИНЫ\",\n            [\"THE MATRIX SOVEREIGN\"]=\"ВЛАДЫКА МАТРИЦЫ\",\n            [\"CINDER ALPHA\"]=\"ПЕПЕЛЬНЫЙ АЛЬФА\",\n            [\"MOSSHEART COLOSSUS\"]=\"КОЛОСС МОХОВОГО СЕРДЦА\",\n            [\"MATRIX SOVEREIGN\"]=\"ВЛАДЫКА МАТРИЦЫ\",\n            [\"FIRST CLEAR\"]=\"ПЕРВОЕ ПРОХОЖДЕНИЕ\",\n            [\"REPLAY CLEAR\"]=\"ПОВТОРНОЕ ПРОХОЖДЕНИЕ\",\n            [\"FIRST CLEAR REWARD:\"]=\"НАГРАДА ЗА ПЕРВОЕ ПРОХОЖДЕНИЕ:\",\n            [\"REPLAY: FIRST-CLEAR REWARD ALREADY CLAIMED\"]=\"ПОВТОР: НАГРАДА ЗА ПЕРВОЕ ПРОХОЖДЕНИЕ УЖЕ ПОЛУЧЕНА\",\n            [\"NO CAMPAIGN STAGE SELECTED\"]=\"ЭТАП КАМПАНИИ НЕ ВЫБРАН\",\n            [\"ACHIEVEMENTS  //  MATRIX LEGACY\"]=\"ДОСТИЖЕНИЯ  //  НАСЛЕДИЕ МАТРИЦЫ\",\n            [\"YOUR SUMMONED TEAM  //  LEVELS • STATS • EQUIPMENT\"]=\"ВАША КОМАНДА  //  УРОВНИ • ХАРАКТЕРИСТИКИ • СНАРЯЖЕНИЕ\",\n            [\"GLIKA GUARDIAN CODEX\"]=\"КОДЕКС ХРАНИТЕЛЕЙ GLIKA\",\n            [\"REPLAY STAGE\"]=\"ПОВТОРИТЬ ЭТАП\",\n            [\"REPLAY FINAL\"]=\"ПОВТОРИТЬ ФИНАЛ\",\n            [\"INFERNO CLAW\"]=\"АДСКИЙ КОГОТЬ\",\n            [\"VERDANT RENEWAL\"]=\"ЖИВОЕ ВОЗРОЖДЕНИЕ\",\n            [\"STONE AEGIS\"]=\"КАМЕННАЯ ЭГИДА\",\n            [\"GLACIAL LOCK\"]=\"ЛЕДЯНАЯ ОКОВА\",\n            [\"CHAIN LIGHTNING\"]=\"ЦЕПНАЯ МОЛНИЯ\",\n            [\"Ashes of the Alpha\"]=\"Пепел Альфы\",\n            [\"Heart of Deepwood\"]=\"Сердце Глубоколесья\",\n            [\"End of the Matrix\"]=\"Конец Матрицы\",\n            [\"Battle-Hardened\"]=\"Закалённый в боях\",\n            [\"Fully Equipped\"]=\"Полное снаряжение\",\n            [\"Guardian Ascension\"]=\"Вознесение хранителя\",\n            [\"Complete stage 1.\"]=\"Пройдите первый этап.\",\n            [\"Defeat Cinder Alpha.\"]=\"Победите Пепельного Альфу.\",\n            [\"Defeat the Mossheart Colossus.\"]=\"Победите Колосса Мохового Сердца.\",\n            [\"Complete the final campaign stage.\"]=\"Завершите последний этап кампании.\",\n            [\"Win 10 campaign battles.\"]=\"Одержите 10 побед в кампании.\",\n            [\"Equip all five guardians.\"]=\"Экипируйте всех пятерых хранителей.\",\n            [\"Raise any guardian to level 5.\"]=\"Повысьте уровень любого хранителя до пятого.\",\n            [\"Matrix Core\"]=\"Ядро Матрицы\",\n            [\"Compact energy heart.\"]=\"Компактное энергетическое ядро.\",\n            [\"Emerald Cloak\"]=\"Изумрудный плащ\",\n            [\"Living defensive weave.\"]=\"Живое защитное плетение.\",\n            [\"Volt Talisman\"]=\"Талисман Вольта\",\n            [\"Charged speed focus.\"]=\"Заряженный ускоритель.\",\n            [\"Titan Plate\"]=\"Плита титана\",\n            [\"Heavy ancient armour.\"]=\"Тяжёлая древняя броня.\",\n            [\"Ignis Sigil\"]=\"Печать Игниса\",\n            [\"Blazing attack amplifier.\"]=\"Усилитель огненной атаки.\",\n            [\"PROGRESS SAVE FAILED — stage rewards were not committed.\"]=\"ОШИБКА СОХРАНЕНИЯ — награды этапа не были записаны.\",\n            [\"REPLAY CLEAR — FIRST-CLEAR REWARDS ALREADY CLAIMED.\"]=\"ПОВТОРНОЕ ПРОХОЖДЕНИЕ — награда за первое прохождение уже получена.\",\n            [\"BRUM'S STONE AEGIS IS AT MAXIMUM CAPACITY (\"]=\"КАМЕННАЯ ЭГИДА BRUM ДОСТИГЛА ПРЕДЕЛЬНОЙ ЁМКОСТИ (\",\n            [\"[UNLOCKED] \"]=\"[ОТКРЫТО] \",\n            [\"[LOCKED] \"]=\"[ЗАКРЫТО] \",\n            [\"SUMMONER LEVEL UP!  LV.\"]=\"ПОВЫШЕНИЕ УРОВНЯ ПРИЗЫВАТЕЛЯ! УР.\",\n            [\" LEVEL UP!  LV.\"]=\" ПОВЫШЕНИЕ УРОВНЯ! УР.\",\n            [\"VICTORY  //  \"]=\"ПОБЕДА  //  \",\n            [\"FIRST CLEAR — \"]=\"ПЕРВОЕ ПРОХОЖДЕНИЕ — \",\n            [\" GOLD, \"]=\" ЗОЛОТА, \",\n            [\" XP. LEVEL \"]=\" ОПЫТА. УРОВЕНЬ \",\n            [\"GUARDIAN: \"]=\"ХРАНИТЕЛЬ: \",\n            [\"  (CHANGE)\"]=\"  (СМЕНИТЬ)\",\n            [\"  //  EQUIPPED\"]=\"  //  ЭКИПИРОВАНО\",\n            [\"  //  IN USE: \"]=\"  //  ИСПОЛЬЗУЕТСЯ: \",\n            [\"  //  OWNED\"]=\"  //  В НАЛИЧИИ\",\n            [\"PURCHASED \"]=\"КУПЛЕНО \",\n            [\". EQUIP IT TO \"]=\". ЭКИПИРУЙТЕ НА \",\n            [\"EQUIPPED TO \"]=\"ЭКИПИРОВАНО НА \",\n            [\"EQUIP \"]=\"ЭКИПИРОВАТЬ \",\n            [\"BUY \"]=\"КУПИТЬ \",\n            [\"   ATK \"]=\"   АТК \",\n            [\"   DEF \"]=\"   ЗАЩ \",\n            [\"   SPD \"]=\"   СКР. \",\n            [\"  ATK \"]=\"  АТК \",\n            [\"  DEF \"]=\"  ЗАЩ \",\n            [\"  SPD \"]=\"  СКР. \",\n            [\"  GEAR: \"]=\"  СНАРЯЖЕНИЕ: \",\n            [\"ENTERING \"]=\"ВХОД: \",\n            [\"   //   BOSS ENCOUNTER: \"]=\"   //   БОСС: \",\n            [\"FIRST CLEAR REWARD: \"]=\"НАГРАДА ЗА ПЕРВОЕ ПРОХОЖДЕНИЕ: \",\n            [\" GOLD  •  \"]=\" ЗОЛОТА  •  \",\n            [\"  //  STAGE \"]=\"  //  ЭТАП \",\n            [\"  /  STAGE \"]=\"  /  ЭТАП \",\n            [\"GLIKA  //  SUMMONERS     \"]=\"GLIKA  //  ПРИЗЫВАТЕЛИ     \",\n            [\"EMPTY\"]=\"ПУСТО\",\n            [\"PURCHASED\"]=\"КУПЛЕНО\",\n            [\"EQUIP\"]=\"ЭКИПИРОВАТЬ\",\n            [\"BUY\"]=\"КУПИТЬ\",\n            [\"EQUIPPED\"]=\"ЭКИПИРОВАНО\",\n            [\"OWNED\"]=\"В НАЛИЧИИ\",\n            [\"NOT ENOUGH GOLD FOR \"]=\"НЕДОСТАТОЧНО ЗОЛОТА ДЛЯ ПОКУПКИ \",\n            [\"COULD NOT EQUIP \"]=\"НЕ УДАЛОСЬ ЭКИПИРОВАТЬ \",\n            [\"EQUIP IT TO \"]=\"ЭКИПИРУЙТЕ ЕГО НА \",\n            [\"Target selected: \"]=\"Выбрана цель: \",\n            [\" suffers \"]=\" получает \",\n            [\" burn damage.\"]=\" урона от горения.\",\n            [\" loses its turn.\"]=\" пропускает ход.\",\n            [\" is charging \"]=\" готовит \",\n            [\". BRACE FOR IMPACT!\"]=\" . ГОТОВЬТЕСЬ К УДАРУ!\",\n            [\" uses ROOT MEND: \"]=\" применяет «Лечение корнями»: \",\n            [\" recovers \"]=\" восстанавливает \",\n            [\" HP.\"]=\" ед. здоровья.\",\n            [\" raises STONE WALL: +\"]=\" возводит «Каменную стену»: +\",\n            [\" shield.\"]=\" ед. щита.\",\n            [\" uses FROST BIND: \"]=\" применяет «Ледяные оковы»: \",\n            [\" will lose its next turn.\"]=\" пропустит следующий ход.\",\n            [\" uses STATIC BURST: \"]=\" применяет «Статический разряд»: \",\n            [\" is stunned.\"]=\" оглушён.\",\n            [\" enters PHASE TWO! Its attack power rises.\"]=\" переходит во вторую фазу! Его сила атаки возрастает.\",\n            [\" casts ANCIENT REGENERATION!\"]=\" применяет «Древнее восстановление»!\",\n            [\" unleashes MATRIX PULSE!\"]=\" высвобождает «Импульс Матрицы»!\",\n            [\" unleashes INFERNO WAVE!\"]=\" обрушивает «Волну Инферно»!\",\n            [\"Skill recharging: \"]=\"Перезарядка умения: \",\n            [\" turns.\"]=\" ход.\",\n            [\" braces behind an energy guard.\"]=\" укрывается за энергетическим щитом.\",\n            [\" restores \"]=\" восстанавливает \",\n            [\" calls VERDANT RENEWAL. \"]=\" призывает «Живое возрождение». \",\n            [\" raises STONE AEGIS: +\"]=\" поднимает «Каменную эгиду»: +\",\n            [\" shield (\"]=\" щита (\",\n            [\" is burning for 3 turns.\"]=\" горит ещё 3 хода.\",\n            [\" chains lightning into\"]=\" направляет цепную молнию в \",\n            [\" resists repeated control and keeps its turn.\"]=\" сопротивляется повторному контролю и сохраняет ход.\",\n            [\" is frozen for one turn.\"]=\" заморожен на один ход.\",\n            [\" is stunned for one turn.\"]=\" оглушён на один ход.\",\n            [\"  //  ELEMENTAL ADVANTAGE!\"]=\"  //  СТИХИЙНОЕ ПРЕИМУЩЕСТВО!\",\n            [\"  //  RESISTED\"]=\"  //  СОПРОТИВЛЕНИЕ\",\n            [\"Floating Recovery\"]=\"Восстановление\",\n            [\"Floating Damage\"]=\"Урон\",\n            [\"Chest\"]=\"Грудь\",\n            [\"Torso\"]=\"Торс\",\n            [\"Head\"]=\"Голова\",\n            [\"Shoulder_L\"]=\"Левое плечо\",\n            [\"Shoulder_R\"]=\"Правое плечо\",\n            [\"Elemental Impact\"]=\"Стихийный удар\",\n            [\"Summoner Rune\"]=\"Руна призывателя\",\n            [\"Corruption Rune\"]=\"Руна порчи\",\n            [\"Frozen Crystal Spire\"]=\"Шпиль ледяного кристалла\",\n            [\"Ancient Deepwood Tree\"]=\"Древо Глубоколесья\",\n            [\"Deepwood Canopy\"]=\"Кроны Глубоколесья\",\n            [\"Emerald Valley Monolith\"]=\"Монолит Изумрудной долины\",\n            [\"Emerald Key Light\"]=\"Свет изумрудного ключа\",\n            [\"Frozen Ruins Battlefield\"]=\"Поле боя «Замёрзшие руины»\",\n            [\"Deepwood Battlefield\"]=\"Поле боя «Глубоколесье»\",\n            [\"Emerald Battlefield\"]=\"Изумрудное поле боя\",\n            [\"VERDANT RENEWAL IS UNNECESSARY — ALL LIVING GUARDIANS ARE AT FULL HEALTH.\"]=\"ВОЗРОЖДЕНИЕ ЛЕСА НЕ ТРЕБУЕТСЯ — ЗДОРОВЬЕ ВСЕХ ЖИВЫХ ХРАНИТЕЛЕЙ ВОССТАНОВЛЕНО.\",\n            [\"BOSS ENCOUNTER: \"]=\"БОСС: \",\n            [\"INFERNO WAVE\"]=\"ВОЛНА ИНФЕРНО\",\n            [\"ANCIENT REGENERATION\"]=\"ДРЕВНЕЕ ВОССТАНОВЛЕНИЕ\",\n            [\"MATRIX PULSE\"]=\"ИМПУЛЬС МАТРИЦЫ\",\n            [\"ROOT MEND\"]=\"ЛЕЧЕНИЕ КОРНЯМИ\",\n            [\"STONE WALL\"]=\"КАМЕННАЯ СТЕНА\",\n            [\"FROST BIND\"]=\"ЛЕДЯНЫЕ ОКОВЫ\",\n            [\"STATIC BURST\"]=\"СТАТИЧЕСКИЙ РАЗРЯД\",\n            [\"ELEMENTAL ADVANTAGE\"]=\"СТИХИЙНОЕ ПРЕИМУЩЕСТВО\",\n            [\"FIRE\"]=\"ОГОНЬ\",\n            [\"NATURE\"]=\"ПРИРОДА\",\n            [\"EARTH\"]=\"ЗЕМЛЯ\",\n            [\"ICE\"]=\"ЛЁД\",\n            [\"ELECTRIC\"]=\"ЭЛЕКТРИЧЕСТВО\",\n            [\"HP \"]=\"ЗДР \",\n            [\"ATK \"]=\"АТК \",\n            [\"DEF \"]=\"ЗАЩ \",\n            [\"BLOCK\"]=\"БЛОК\",\n            [\"LV.\"]=\"УР.\",\n            [\"IN USE: \"]=\"ИСПОЛЬЗУЕТСЯ: \",\n            [\"CHANGE\"]=\"СМЕНИТЬ\",\n        };\n\n        // These are UI labels with explicit separators, not arbitrary word substitutions.\n        private static readonly string[,] Labels =\n        {\n            {\"BOSS ENCOUNTER: \", \"БОСС: \"}, {\"GUARDIAN: \", \"ХРАНИТЕЛЬ: \"},\n            {\"ENTERING \", \"ВХОД: \"}, {\"  GEAR: \", \"  СНАРЯЖЕНИЕ: \"},\n            {\"ROUND \", \"РАУНД \"}, {\"CHAPTER \", \"ГЛАВА \"}, {\"STAGE \", \"ЭТАП \"},\n            {\"CLEARED\", \"ПРОЙДЕНО\"}, {\" LVL \", \" УР. \"}, {\" LVL\", \" УР.\"},\n            {\" GOLD \", \" ЗОЛОТО \"}, {\" XP \", \" ОПЫТ \"}, {\"TARGET: \", \"ЦЕЛЬ: \"},\n            {\" SPD \", \" СКР. \"}, {\"SHIELD \", \"ЩИТ \"}, {\"BURN \", \"ГОРЕНИЕ \"},\n            {\"FROZEN \", \"ЗАМОРОЖЕН \"}, {\"STUN \", \"ОГЛУШЁН \"}, {\"GUARD\", \"ЗАЩИТА\"},\n            {\"NORMAL\", \"ОБЫЧНОЕ СОСТОЯНИЕ\"}, {\"READY\", \"ГОТОВ\"}, {\" CD \", \" ПЕРЕЗАРЯДКА \"}\n        };\n\n        public static string Translate(string value)\n        {\n            if (string.IsNullOrEmpty(value)) return value;\n            if (Phrases.TryGetValue(value, out var exact)) return exact;\n\n            // Longest phrases first: EQUIPPED must be processed before EQUIP.\n            var keys = new List<string>(Phrases.Keys);\n            keys.Sort((left, right) => right.Length.CompareTo(left.Length));\n            string result = value;\n            foreach (var key in keys)\n                if (key.Length > 2)\n                    result = ReplaceBoundedIgnoreCase(result, key, Phrases[key]);\n\n            for (int i = 0; i < Labels.GetLength(0); i++)\n                result = ReplaceBoundedIgnoreCase(result, Labels[i,0], Labels[i,1]);\n            return result;\n        }\n\n        private static string ReplaceBoundedIgnoreCase(string source, string oldValue, string newValue)\n        {\n            int index = 0;\n            while ((index = source.IndexOf(oldValue, index, StringComparison.OrdinalIgnoreCase)) >= 0)\n            {\n                int end = index + oldValue.Length;\n                bool leftBoundary = index == 0 || !char.IsLetterOrDigit(oldValue[0]) ||\n                    !char.IsLetterOrDigit(source[index - 1]);\n                bool rightBoundary = end >= source.Length || !char.IsLetterOrDigit(oldValue[oldValue.Length - 1]) ||\n                    !char.IsLetterOrDigit(source[end]);\n                if (leftBoundary && rightBoundary)\n                {\n                    source = source.Substring(0,index) + newValue + source.Substring(end);\n                    index += newValue.Length;\n                }\n                else index = end;\n            }\n            return source;\n        }\n\n        private static string ReplaceIgnoreCase(string source, string oldValue, string newValue)\n        {\n            int index = 0;\n            while ((index = source.IndexOf(oldValue, index, StringComparison.OrdinalIgnoreCase)) >= 0)\n            {\n                source = source.Substring(0,index) + newValue + source.Substring(index + oldValue.Length);\n                index += newValue.Length;\n            }\n            return source;\n        }\n    }\n\n    public sealed class GlikaRussianLocalizationInstaller : MonoBehaviour\n    {\n        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]\n        private static void Install()\n        {\n            SceneManager.sceneLoaded -= OnSceneLoaded;\n            SceneManager.sceneLoaded += OnSceneLoaded;\n            TranslateScene();\n        }\n        private static void OnSceneLoaded(Scene scene, LoadSceneMode mode) { TranslateScene(); }\n        private static void TranslateScene()\n        {\n            // One scan per scene. Runtime-generated text is translated at its assignment site.\n            var ui = FindObjectsByType<Text>(FindObjectsInactive.Include, FindObjectsSortMode.None);\n            for (int i = 0; i < ui.Length; i++)\n                if (ui[i] != null) ui[i].text = GlikaRussianLocalization.Translate(ui[i].text);\n            var meshes = FindObjectsByType<TextMesh>(FindObjectsInactive.Include, FindObjectsSortMode.None);\n            for (int i = 0; i < meshes.Length; i++)\n                if (meshes[i] != null) meshes[i].text = GlikaRussianLocalization.Translate(meshes[i].text);\n        }\n    }\n}", encoding="utf-8")

# Translate static scene text once and dynamic text at assignment sites.
replacements = [
    ('            text.text=ally ? displayName+"  Lv."+creatureLevel : displayName;text.fontSize=isBoss?52:44;text.characterSize=.065f;',
     '            label.AddComponent<GlikaNameplateBillboard>();text.text=GlikaRussianLocalization.Translate(ally ? displayName+"  Lv."+creatureLevel : displayName);text.fontSize=isBoss?52:44;text.characterSize=.065f;'),
    ('            text.text=value;text.fontSize=size;text.alignment=alignment;text.color=color;return text;',
     '            text.text=GlikaRussianLocalization.Translate(value);text.fontSize=size;text.alignment=alignment;text.color=color;return text;'),
    ('            text.text=caption;text.fontSize=22;text.alignment=TextAnchor.MiddleCenter;text.color=new Color(.5f,1,.72f);',
     '            text.text=GlikaRussianLocalization.Translate(caption);text.fontSize=22;text.alignment=TextAnchor.MiddleCenter;text.color=new Color(.5f,1,.72f);'),
    ('            text.text = value;',
     '            text.text = GlikaRussianLocalization.Translate(value);'),
    ('            text.text = absorbed > 0 ? "-" + damage + "  (+" + absorbed + " BLOCK)" : "-" + damage;',
     '            text.text = GlikaRussianLocalization.Translate(absorbed > 0 ? "-" + damage + "  (+" + absorbed + " BLOCK)" : "-" + damage);'),
    ('            collectionText.text = string.Join("\\n", lines);',
     '            collectionText.text = GlikaRussianLocalization.Translate(string.Join("\\n", lines));'),
    ('            guardianButton.GetComponentInChildren<Text>().text = "GUARDIAN: " + guardianId + "  (CHANGE)";',
     '            guardianButton.GetComponentInChildren<Text>().text = GlikaRussianLocalization.Translate("GUARDIAN: " + guardianId + "  (CHANGE)");'),
    ('            statusText.text="GLIKA  //  SUMMONERS     "+stageLabel;',
     '            statusText.text=GlikaRussianLocalization.Translate("GLIKA  //  SUMMONERS     "+stageLabel);'),
    ('                stageInfoText.text = BuildStageInfo();',
     '                stageInfoText.text = GlikaRussianLocalization.Translate(BuildStageInfo());'),
    ('            turnText.text=battleStarted',
     '            turnText.text=GlikaRussianLocalization.Translate(battleStarted'),
    ('                : "LVL "+CampaignProgress.PlayerLevel+"  XP "+CampaignProgress.ExperienceIntoLevel+"/"+CampaignProgress.ExperienceToNextLevel+"  |  GOLD "+CampaignProgress.Current.GoldBalance+"  |  "+CampaignProgress.HighestCompletedStage+"/"+CampaignCatalog.StageCount+" CLEARED";',
     '                : "LVL "+CampaignProgress.PlayerLevel+"  XP "+CampaignProgress.ExperienceIntoLevel+"/"+CampaignProgress.ExperienceToNextLevel+"  |  GOLD "+CampaignProgress.Current.GoldBalance+"  |  "+CampaignProgress.HighestCompletedStage+"/"+CampaignCatalog.StageCount+" CLEARED");'),
    ('                    skillLabel.text=active==null?"SKILL":SkillName(active.Name)+(active.Cooldown>0?"  //  CD "+active.Cooldown:"");',
     '                    skillLabel.text=GlikaRussianLocalization.Translate(active==null?"SKILL":SkillName(active.Name)+(active.Cooldown>0?"  //  CD "+active.Cooldown:""));'),
    ('            if(logText==null)return;logText.text=message+"\\n"+logText.text;',
     '            if(logText==null)return;message=GlikaRussianLocalization.Translate(message);var linesBefore=logText.text.Split(\'\\n\');if(linesBefore.Length>0 && linesBefore[0]==message)return;logText.text=message+"\\n"+logText.text;'),
    ('                    statusText.text="DEFEAT";',
     '                    statusText.text=GlikaRussianLocalization.Translate("DEFEAT");'),
    ('                        continueButton.GetComponentInChildren<Text>().text="RETRY";',
     '                        continueButton.GetComponentInChildren<Text>().text=GlikaRussianLocalization.Translate("RETRY");'),
    ('                    statusText.text=saved?"VICTORY  //  "+currentStage.Title.ToUpperInvariant():"VICTORY";',
     '                    statusText.text=GlikaRussianLocalization.Translate(saved?"VICTORY  //  "+currentStage.Title.ToUpperInvariant():"VICTORY");'),
    ('                        continueButton.GetComponentInChildren<Text>().text = !saved ? "REPLAY STAGE" :\n                            currentStage != null && currentStage.StageNumber == CampaignCatalog.StageCount ? "REPLAY FINAL" : "NEXT STAGE";',
     '                        continueButton.GetComponentInChildren<Text>().text = GlikaRussianLocalization.Translate(!saved ? "REPLAY STAGE" :\n                            currentStage != null && currentStage.StageNumber == CampaignCatalog.StageCount ? "REPLAY FINAL" : "NEXT STAGE");'),
    ('                turnText.text="BATTLE COMPLETE";',
     '                turnText.text=GlikaRussianLocalization.Translate("BATTLE COMPLETE");'),
    ('                label.text = actionLabel + "\\n" + item.Description + "  |  HP " + Signed(item.Health) +\n                    "  ATK " + Signed(item.Attack) + "  DEF " + Signed(item.Defense) + "  SPD " + Signed(item.Speed);',
     '                label.text = GlikaRussianLocalization.Translate(actionLabel + "\\n" + item.Description + "  |  HP " + Signed(item.Health) +\n                    "  ATK " + Signed(item.Attack) + "  DEF " + Signed(item.Defense) + "  SPD " + Signed(item.Speed));')
]
for old_text, new_text in replacements:
    if old_text not in s:
        raise AssertionError("Dynamic localization replacement not found: " + old_text[:70])
    s = s.replace(old_text, new_text, 1)

# Improve combat readability: layered elemental impact, visible lunge and hit response.
impact_start = s.index("        private IEnumerator AnimateImpact(")
impact_end = s.index("        private void ShowStageSelection()", impact_start)
impact_code = r'''        private IEnumerator AnimateImpact(Vector3 position, Color color)
        {
            // Three short expanding energy rings plus a bright core and radial sparks.
            // All effects share the retained URP unlit material; no runtime material allocations.
            var material = Resources.Load<Material>("GLIKA_RuntimeUnlit");
            if (material == null) yield break;

            var effects = new List<Transform>();
            var renderers = new List<Renderer>();
            var startPositions = new List<Vector3>();
            var endPositions = new List<Vector3>();
            var startScales = new List<Vector3>();

            for (int i = 0; i < 3; i++)
            {
                var ring = GameObject.CreatePrimitive(PrimitiveType.Sphere);
                ring.name = "GLIKA Impact Ring " + i;
                ring.transform.position = position + Vector3.up * (i * .035f);
                ring.transform.localScale = new Vector3(.16f, .025f, .16f);
                var collider = ring.GetComponent<Collider>();
                if (collider != null) Destroy(collider);
                var renderer = ring.GetComponent<Renderer>();
                renderer.sharedMaterial = material;
                var block = new MaterialPropertyBlock();
                Color ringColor = Color.Lerp(color, Color.white, i * .16f);
                block.SetColor("_BaseColor", ringColor);
                block.SetColor("_Color", ringColor);
                block.SetColor("_EmissionColor", ringColor * 2.1f);
                renderer.SetPropertyBlock(block);
                effects.Add(ring.transform);
                renderers.Add(renderer);
                startPositions.Add(ring.transform.position);
                endPositions.Add(ring.transform.position + Vector3.up * (.08f + i * .035f));
                startScales.Add(ring.transform.localScale);
            }

            var core = GameObject.CreatePrimitive(PrimitiveType.Sphere);
            core.name = "GLIKA Impact Core";
            core.transform.position = position;
            core.transform.localScale = Vector3.one * .12f;
            var coreCollider = core.GetComponent<Collider>();
            if (coreCollider != null) Destroy(coreCollider);
            var coreRenderer = core.GetComponent<Renderer>();
            coreRenderer.sharedMaterial = material;
            var coreBlock = new MaterialPropertyBlock();
            coreBlock.SetColor("_BaseColor", Color.white);
            coreBlock.SetColor("_Color", Color.white);
            coreBlock.SetColor("_EmissionColor", color * 2.8f);
            coreRenderer.SetPropertyBlock(coreBlock);
            effects.Add(core.transform);
            renderers.Add(coreRenderer);
            startPositions.Add(position);
            endPositions.Add(position + Vector3.up * .18f);
            startScales.Add(Vector3.one * .12f);

            const int sparkCount = 7;
            for (int i = 0; i < sparkCount; i++)
            {
                float angle = (Mathf.PI * 2f * i / sparkCount) + UnityEngine.Random.Range(-.18f, .18f);
                Vector3 direction = new Vector3(Mathf.Cos(angle), UnityEngine.Random.Range(.35f, 1.1f), Mathf.Sin(angle)).normalized;
                var spark = GameObject.CreatePrimitive(PrimitiveType.Sphere);
                spark.name = "GLIKA Impact Spark";
                spark.transform.position = position + direction * .12f;
                float size = UnityEngine.Random.Range(.045f, .075f);
                spark.transform.localScale = Vector3.one * size;
                var sparkCollider = spark.GetComponent<Collider>();
                if (sparkCollider != null) Destroy(sparkCollider);
                var sparkRenderer = spark.GetComponent<Renderer>();
                sparkRenderer.sharedMaterial = material;
                var sparkBlock = new MaterialPropertyBlock();
                sparkBlock.SetColor("_BaseColor", color);
                sparkBlock.SetColor("_Color", color);
                sparkBlock.SetColor("_EmissionColor", color * 2.4f);
                sparkRenderer.SetPropertyBlock(sparkBlock);
                effects.Add(spark.transform);
                renderers.Add(sparkRenderer);
                startPositions.Add(spark.transform.position);
                endPositions.Add(position + direction * UnityEngine.Random.Range(.65f, 1.05f));
                startScales.Add(Vector3.one * size);
            }

            const float duration = .42f;
            float elapsed = 0f;
            while (elapsed < duration)
            {
                elapsed += Time.deltaTime;
                float t = Mathf.Clamp01(elapsed / duration);
                float eased = 1f - Mathf.Pow(1f - t, 2.4f);
                for (int i = 0; i < effects.Count; i++)
                {
                    if (effects[i] == null) continue;
                    if (i < 3)
                    {
                        float radius = Mathf.Lerp(.16f, 1.45f + i * .18f, eased);
                        effects[i].localScale = new Vector3(radius, .018f, radius);
                        effects[i].position = Vector3.Lerp(startPositions[i], endPositions[i], eased);
                    }
                    else if (i == 3)
                    {
                        float pulse = t < .22f ? Mathf.Lerp(.12f, .48f, t / .22f) : Mathf.Lerp(.48f, .025f, (t - .22f) / .78f);
                        effects[i].localScale = Vector3.one * pulse;
                    }
                    else
                    {
                        effects[i].position = Vector3.Lerp(startPositions[i], endPositions[i], eased);
                        float scale = Mathf.Lerp(1f, .08f, t);
                        effects[i].localScale = startScales[i] * scale;
                    }
                }
                yield return null;
            }
            foreach (var effect in effects)
                if (effect != null) Destroy(effect.gameObject);
        }

'''
s = s[:impact_start] + impact_code + s[impact_end:]

strike_start = s.index("        private IEnumerator AnimateStrike(")
strike_end = s.index("        private IEnumerator AnimateHitReaction(", strike_start)
strike_code = r'''        private IEnumerator AnimateStrike(Transform attacker, Transform target)
        {
            if (attacker == null || target == null || attacker.parent == null) yield break;
            Vector3 start = attacker.localPosition;
            Quaternion startRotation = attacker.localRotation;
            Vector3 direction = (target.position - attacker.position).normalized;
            Vector3 destination = attacker.parent.InverseTransformPoint(attacker.position + direction * 1.15f);
            const float forwardTime = .16f;
            float elapsed = 0f;
            while (elapsed < forwardTime && attacker != null)
            {
                elapsed += Time.deltaTime;
                float t = Mathf.Clamp01(elapsed / forwardTime);
                float punch = t * t * (3f - 2f * t);
                attacker.localPosition = Vector3.Lerp(start, destination, punch);
                attacker.localRotation = startRotation * Quaternion.Euler(-8f * Mathf.Sin(t * Mathf.PI), 0f, 0f);
                yield return null;
            }
            const float returnTime = .2f;
            elapsed = 0f;
            while (elapsed < returnTime && attacker != null)
            {
                elapsed += Time.deltaTime;
                float t = Mathf.Clamp01(elapsed / returnTime);
                attacker.localPosition = Vector3.Lerp(destination, start, t * t * (3f - 2f * t));
                attacker.localRotation = Quaternion.Slerp(attacker.localRotation, startRotation, t);
                yield return null;
            }
            if (attacker != null)
            {
                attacker.localPosition = start;
                attacker.localRotation = startRotation;
            }
        }

'''
s = s[:strike_start] + strike_code + s[strike_end:]

hit_start = s.index("        private IEnumerator AnimateHitReaction(")
hit_end = s.index("        private IEnumerator AnimateImpact(", hit_start)
hit_code = r'''        private IEnumerator AnimateHitReaction(Transform target)
        {
            if (target == null) yield break;
            Vector3 original = target.localPosition;
            Quaternion originalRotation = target.localRotation;
            const float duration = .24f;
            float elapsed = 0f;
            while (elapsed < duration && target != null)
            {
                elapsed += Time.deltaTime;
                float t = Mathf.Clamp01(elapsed / duration);
                float envelope = 1f - t;
                float shake = Mathf.Sin(elapsed * 82f) * .14f * envelope;
                target.localPosition = original + Vector3.right * shake;
                target.localRotation = originalRotation * Quaternion.Euler(0f, 0f, Mathf.Sin(elapsed * 54f) * 5f * envelope);
                yield return null;
            }
            if (target != null)
            {
                target.localPosition = original;
                target.localRotation = originalRotation;
            }
        }

'''
s = s[:hit_start] + hit_code + s[hit_end:]


# IGNIS signature skill: a distinct forward-moving inferno with curling flame tongues.
ignis_call_old = '''                    DealDamage(active,target,power,"unleashes "+active.Name+" skill on");'''
ignis_call_new = '''                    if (active.Name == "IGNIS" &&
                        visuals.TryGetValue(active, out var ignisAttacker) &&
                        visuals.TryGetValue(target, out var ignisVictim))
                        StartCoroutine(AnimateIgnisFlame(ignisAttacker.transform, ignisVictim.transform));
                    DealDamage(active,target,power,"unleashes "+active.Name+" skill on");'''
assert ignis_call_old in s, "IGNIS skill damage call not found"
s = s.replace(ignis_call_old, ignis_call_new, 1)

ignis_method = r"""
        private IEnumerator AnimateIgnisFlame(Transform attacker, Transform target)
        {
            if (attacker == null || target == null) yield break;
            var material = Resources.Load<Material>("GLIKA_RuntimeUnlit");
            if (material == null)
            {
                Debug.LogWarning("[GLIKA] IGNIS flame skipped: GLIKA_RuntimeUnlit is missing.");
                yield break;
            }

            Vector3 origin = attacker.position + Vector3.up * 1.05f;
            Vector3 destination = target.position + Vector3.up * .95f;
            Vector3 direction = (destination - origin).normalized;
            float distance = Vector3.Distance(origin, destination);
            if (distance < .25f) yield break;

            Vector3 side = Vector3.Cross(direction, Vector3.up).normalized;
            if (side.sqrMagnitude < .01f) side = Vector3.right;

            const int flameCount = 5;
            var flames = new List<Transform>();
            var offsets = new List<Vector3>();
            var widths = new List<float>();
            var colors = new List<Color>();

            for (int i = 0; i < flameCount; i++)
            {
                var flame = GameObject.CreatePrimitive(PrimitiveType.Sphere);
                flame.name = i == 0 ? "IGNIS Inferno Core" : "IGNIS Flame Tongue " + i;
                var collider = flame.GetComponent<Collider>();
                if (collider != null) Destroy(collider);

                float lane = i == 0 ? 0f : (i % 2 == 0 ? 1f : -1f) * (.10f + (i / 2) * .075f);
                float height = i == 0 ? 0f : Mathf.Sin(i * 2.1f) * .12f;
                float width = i == 0 ? .24f : .105f + (i % 2) * .025f;
                Color flameColor = i == 0
                    ? new Color(1f, .78f, .24f, 1f)
                    : (i % 2 == 0 ? new Color(1f, .24f, .035f, 1f) : new Color(1f, .48f, .055f, 1f));

                var renderer = flame.GetComponent<Renderer>();
                renderer.sharedMaterial = material;
                var block = new MaterialPropertyBlock();
                block.SetColor("_BaseColor", flameColor);
                block.SetColor("_Color", flameColor);
                block.SetColor("_EmissionColor", flameColor * (i == 0 ? 3.2f : 2.2f));
                renderer.SetPropertyBlock(block);

                flames.Add(flame.transform);
                offsets.Add(side * lane + Vector3.up * height);
                widths.Add(width);
                colors.Add(flameColor);
            }

            const float duration = .34f;
            float elapsed = 0f;
            while (elapsed < duration)
            {
                elapsed += Time.deltaTime;
                float t = Mathf.Clamp01(elapsed / duration);
                float travel = t * t * (3f - 2f * t);
                for (int i = 0; i < flames.Count; i++)
                {
                    if (flames[i] == null) continue;
                    float flutter = Mathf.Sin(t * 15f + i * 1.7f) * .045f * (1f - t * .45f);
                    Vector3 lateral = offsets[i] + side * flutter;
                    Vector3 point = Vector3.Lerp(origin, destination, travel) + lateral * Mathf.Sin(Mathf.PI * t);
                    flames[i].position = point;
                    flames[i].rotation = Quaternion.LookRotation(direction, Vector3.up) *
                        Quaternion.Euler(0f, 0f, Mathf.Sin(t * 12f + i) * 13f);
                    float taper = Mathf.Lerp(1f, .22f, t);
                    float pulse = 1f + Mathf.Sin(t * 22f + i * 1.3f) * .13f;
                    flames[i].localScale = new Vector3(widths[i] * pulse, widths[i] * pulse, .48f * taper);
                }
                yield return null;
            }

            for (int i = 0; i < flames.Count; i++)
                if (flames[i] != null) Destroy(flames[i].gameObject);
        }

"""
method_marker = "        private void ShowStageSelection()";
assert method_marker in s, "BattlePrototype method insertion point missing"
if "private IEnumerator AnimateIgnisFlame(" not in s:
    s = s.replace(method_marker, ignis_method + method_marker, 1)


# FROST signature skill: flying ice shards followed by a brief crystal freeze cage.
frost_call_old = '''                    if (active.Name == "IGNIS" &&
                        visuals.TryGetValue(active, out var ignisAttacker) &&
                        visuals.TryGetValue(target, out var ignisVictim))
                        StartCoroutine(AnimateIgnisFlame(ignisAttacker.transform, ignisVictim.transform));
                    DealDamage(active,target,power,"unleashes "+active.Name+" skill on");'''
frost_call_new = '''                    if (active.Name == "IGNIS" &&
                        visuals.TryGetValue(active, out var ignisAttacker) &&
                        visuals.TryGetValue(target, out var ignisVictim))
                        StartCoroutine(AnimateIgnisFlame(ignisAttacker.transform, ignisVictim.transform));
                    if (active.Name == "FROST" &&
                        visuals.TryGetValue(active, out var frostAttacker) &&
                        visuals.TryGetValue(target, out var frostVictim))
                        StartCoroutine(AnimateFrostLock(frostAttacker.transform, frostVictim.transform));
                    DealDamage(active,target,power,"unleashes "+active.Name+" skill on");'''
assert frost_call_old in s, "Existing IGNIS skill hook not found"
s = s.replace(frost_call_old, frost_call_new, 1)

frost_method = r"""
        private IEnumerator AnimateFrostLock(Transform attacker, Transform target)
        {
            if (attacker == null || target == null) yield break;
            var material = Resources.Load<Material>("GLIKA_RuntimeUnlit");
            if (material == null)
            {
                Debug.LogWarning("[GLIKA] FROST effect skipped: GLIKA_RuntimeUnlit is missing.");
                yield break;
            }

            Color iceBlue = new Color(.22f, .82f, 1f, 1f);
            Color iceWhite = new Color(.78f, .96f, 1f, 1f);
            Vector3 origin = attacker.position + Vector3.up * 1.05f;
            Vector3 destination = target.position + Vector3.up * .9f;
            Vector3 forward = (destination - origin).normalized;
            Vector3 side = Vector3.Cross(forward, Vector3.up).normalized;
            if (side.sqrMagnitude < .01f) side = Vector3.right;

            const int shardCount = 5;
            var shards = new List<Transform>();
            var shardStarts = new List<Vector3>();
            var shardEnds = new List<Vector3>();
            var shardSizes = new List<float>();

            for (int i = 0; i < shardCount; i++)
            {
                float lane = (i - (shardCount - 1) * .5f) * .16f;
                Vector3 start = origin + side * lane + Vector3.up * (i % 2 == 0 ? .08f : -.06f);
                Vector3 end = destination + side * lane * .55f + Vector3.up * ((i - 2) * .11f);
                var shard = GameObject.CreatePrimitive(PrimitiveType.Cube);
                shard.name = "FROST Flying Ice Shard " + i;
                var collider = shard.GetComponent<Collider>();
                if (collider != null) Destroy(collider);
                shard.transform.position = start;
                float size = i == 2 ? .18f : .115f;
                shard.transform.localScale = new Vector3(size * .55f, size * .55f, size * 2.4f);
                shard.transform.rotation = Quaternion.LookRotation(forward, Vector3.up) *
                    Quaternion.Euler(UnityEngine.Random.Range(-22f, 22f), 0f, UnityEngine.Random.Range(-18f, 18f));
                var renderer = shard.GetComponent<Renderer>();
                renderer.sharedMaterial = material;
                var block = new MaterialPropertyBlock();
                Color shardColor = i % 2 == 0 ? iceWhite : iceBlue;
                block.SetColor("_BaseColor", shardColor);
                block.SetColor("_Color", shardColor);
                block.SetColor("_EmissionColor", shardColor * 2.4f);
                renderer.SetPropertyBlock(block);
                shards.Add(shard.transform);
                shardStarts.Add(start);
                shardEnds.Add(end);
                shardSizes.Add(size);
            }

            const float flightDuration = .3f;
            float elapsed = 0f;
            while (elapsed < flightDuration)
            {
                elapsed += Time.deltaTime;
                float t = Mathf.Clamp01(elapsed / flightDuration);
                float eased = t * t * (3f - 2f * t);
                for (int i = 0; i < shards.Count; i++)
                {
                    if (shards[i] == null) continue;
                    shards[i].position = Vector3.Lerp(shardStarts[i], shardEnds[i], eased);
                    shards[i].Rotate(Vector3.forward, (i % 2 == 0 ? 1f : -1f) * 520f * Time.deltaTime, Space.Self);
                    float pulse = 1f + Mathf.Sin(t * Mathf.PI * 3f + i) * .12f;
                    shards[i].localScale = new Vector3(shardSizes[i] * .55f, shardSizes[i] * .55f, shardSizes[i] * 2.4f) * pulse;
                }
                yield return null;
            }
            foreach (var shard in shards)
                if (shard != null) Destroy(shard.gameObject);

            if (target == null) yield break;

            // Crystal cage: six narrow ice prisms rise around the target, hold briefly, then shatter.
            const int crystalCount = 6;
            var crystals = new List<Transform>();
            var crystalBases = new List<Vector3>();
            for (int i = 0; i < crystalCount; i++)
            {
                float angle = Mathf.PI * 2f * i / crystalCount;
                Vector3 radial = new Vector3(Mathf.Cos(angle), 0f, Mathf.Sin(angle));
                var crystal = GameObject.CreatePrimitive(PrimitiveType.Cube);
                crystal.name = "FROST Freeze Crystal " + i;
                var crystalCollider = crystal.GetComponent<Collider>();
                if (crystalCollider != null) Destroy(crystalCollider);
                Vector3 basePosition = target.position + radial * .58f + Vector3.up * .48f;
                crystal.transform.position = basePosition - Vector3.up * .72f;
                crystal.transform.rotation = Quaternion.LookRotation(radial, Vector3.up) *
                    Quaternion.Euler(0f, 0f, (i % 2 == 0 ? -1f : 1f) * 9f);
                crystal.transform.localScale = new Vector3(.13f, .8f, .13f);
                var crystalRenderer = crystal.GetComponent<Renderer>();
                crystalRenderer.sharedMaterial = material;
                var crystalBlock = new MaterialPropertyBlock();
                Color crystalColor = i % 2 == 0 ? iceBlue : iceWhite;
                crystalBlock.SetColor("_BaseColor", crystalColor);
                crystalBlock.SetColor("_Color", crystalColor);
                crystalBlock.SetColor("_EmissionColor", crystalColor * 2.1f);
                crystalRenderer.SetPropertyBlock(crystalBlock);
                crystals.Add(crystal.transform);
                crystalBases.Add(basePosition);
            }

            const float riseDuration = .2f;
            elapsed = 0f;
            while (elapsed < riseDuration)
            {
                elapsed += Time.deltaTime;
                float t = Mathf.Clamp01(elapsed / riseDuration);
                float eased = 1f - Mathf.Pow(1f - t, 3f);
                for (int i = 0; i < crystals.Count; i++)
                    if (crystals[i] != null)
                        crystals[i].position = Vector3.Lerp(crystalBases[i] - Vector3.up * .72f, crystalBases[i], eased);
                yield return null;
            }

            // Hold the frozen silhouette for a readable beat, without changing gameplay timers.
            yield return new WaitForSeconds(.32f);

            const float shatterDuration = .18f;
            elapsed = 0f;
            while (elapsed < shatterDuration)
            {
                elapsed += Time.deltaTime;
                float t = Mathf.Clamp01(elapsed / shatterDuration);
                for (int i = 0; i < crystals.Count; i++)
                {
                    if (crystals[i] == null) continue;
                    Vector3 radial = (crystalBases[i] - target.position).normalized;
                    crystals[i].position += radial * (Time.deltaTime * 1.8f) + Vector3.up * (Time.deltaTime * .35f);
                    crystals[i].localScale = Vector3.Lerp(new Vector3(.13f, .8f, .13f), Vector3.one * .015f, t);
                }
                yield return null;
            }
            foreach (var crystal in crystals)
                if (crystal != null) Destroy(crystal.gameObject);
        }

"""
method_marker = "        private void ShowStageSelection()";
assert method_marker in s, "BattlePrototype method insertion point missing"
if "private IEnumerator AnimateFrostLock(" not in s:
    s = s.replace(method_marker, frost_method + method_marker, 1)


# VOLT signature skill: branching electric arcs that jump between visible combatants.
volt_call_old = '''                    if (active.Name == "FROST" &&
                        visuals.TryGetValue(active, out var frostAttacker) &&
                        visuals.TryGetValue(target, out var frostVictim))
                        StartCoroutine(AnimateFrostLock(frostAttacker.transform, frostVictim.transform));
                    DealDamage(active,target,power,"unleashes "+active.Name+" skill on");'''
volt_call_new = '''                    if (active.Name == "FROST" &&
                        visuals.TryGetValue(active, out var frostAttacker) &&
                        visuals.TryGetValue(target, out var frostVictim))
                        StartCoroutine(AnimateFrostLock(frostAttacker.transform, frostVictim.transform));
                    if (active.Name == "VOLT" &&
                        visuals.TryGetValue(active, out var voltAttacker) &&
                        visuals.TryGetValue(target, out var voltVictim))
                        StartCoroutine(AnimateVoltChain(voltAttacker.transform, voltVictim.transform));
                    DealDamage(active,target,power,"unleashes "+active.Name+" skill on");'''
assert volt_call_old in s, "Existing FROST skill hook not found"
s = s.replace(volt_call_old, volt_call_new, 1)

volt_method = r"""
        private IEnumerator AnimateVoltChain(Transform attacker, Transform firstTarget)
        {
            if (attacker == null || firstTarget == null) yield break;
            var material = Resources.Load<Material>("GLIKA_RuntimeUnlit");
            if (material == null)
            {
                Debug.LogWarning("[GLIKA] VOLT effect skipped: GLIKA_RuntimeUnlit is missing.");
                yield break;
            }

            Color electricBlue = new Color(.22f, .78f, 1f, 1f);
            Color electricWhite = new Color(.82f, .98f, 1f, 1f);
            var visited = new List<Transform>();
            visited.Add(firstTarget);
            Transform from = attacker;
            Vector3 enemySide = (firstTarget.position - attacker.position).normalized;
            const int maxHops = 3;

            // Each hop selects the nearest not-yet-visited combatant visual.
            // This is a presentation chain only; combat damage remains governed by existing battle logic.
            for (int hop = 0; hop < maxHops; hop++)
            {
                if (from == null) yield break;
                Transform to = null;
                float nearest = float.MaxValue;
                foreach (var entry in visuals)
                {
                    if (entry.Value == null) continue;
                    Transform candidate = entry.Value.transform;
                    if (candidate == attacker || visited.Contains(candidate)) continue;
                    // Keep the chain on the target's side of the battlefield; do not arc back to the caster's formation.
                    if (Vector3.Dot(candidate.position - attacker.position, enemySide) <= .15f) continue;
                    float distance = (candidate.position - from.position).sqrMagnitude;
                    if (distance < nearest)
                    {
                        nearest = distance;
                        to = candidate;
                    }
                }
                if (hop == 0) to = firstTarget;
                if (to == null) break;
                if (!visited.Contains(to)) visited.Add(to);

                Vector3 start = from.position + Vector3.up * 1.05f;
                Vector3 finish = to.position + Vector3.up * .95f;
                Vector3 axis = finish - start;
                float length = axis.magnitude;
                if (length < .05f) { from = to; continue; }

                Vector3 direction = axis / length;
                Vector3 side = Vector3.Cross(direction, Vector3.up).normalized;
                if (side.sqrMagnitude < .01f) side = Vector3.right;
                const int segments = 7;
                var bolts = new List<Transform>();
                var baseScales = new List<Vector3>();
                Vector3 previous = start;
                for (int i = 1; i <= segments; i++)
                {
                    float t = i / (float)segments;
                    Vector3 next = Vector3.Lerp(start, finish, t);
                    if (i < segments)
                    {
                        float jag = Mathf.Sin(i * 19.7f + hop * 3.1f) * .22f;
                        float lift = Mathf.Cos(i * 11.3f + hop) * .14f;
                        next += side * jag + Vector3.up * lift;
                    }
                    Vector3 segment = next - previous;
                    var bolt = GameObject.CreatePrimitive(PrimitiveType.Cube);
                    bolt.name = "VOLT Lightning Arc " + hop + "-" + i;
                    var collider = bolt.GetComponent<Collider>();
                    if (collider != null) Destroy(collider);
                    bolt.transform.position = (previous + next) * .5f;
                    bolt.transform.rotation = Quaternion.FromToRotation(Vector3.up, segment.normalized);
                    float width = i % 2 == 0 ? .045f : .07f;
                    Vector3 scale = new Vector3(width, segment.magnitude * .5f, width);
                    bolt.transform.localScale = scale;
                    var renderer = bolt.GetComponent<Renderer>();
                    renderer.sharedMaterial = material;
                    var block = new MaterialPropertyBlock();
                    Color boltColor = (i % 3 == 0 || hop % 2 == 1) ? electricWhite : electricBlue;
                    block.SetColor("_BaseColor", boltColor);
                    block.SetColor("_Color", boltColor);
                    block.SetColor("_EmissionColor", boltColor * 3.2f);
                    renderer.SetPropertyBlock(block);
                    bolts.Add(bolt.transform);
                    baseScales.Add(scale);
                    previous = next;
                }

                // Fast double-pulse makes the current jump readable before it branches onward.
                const float pulseDuration = .14f;
                float elapsed = 0f;
                while (elapsed < pulseDuration)
                {
                    elapsed += Time.deltaTime;
                    float pulse = .72f + Mathf.Abs(Mathf.Sin(elapsed * 48f)) * .55f;
                    for (int i = 0; i < bolts.Count; i++)
                        if (bolts[i] != null) bolts[i].localScale = baseScales[i] * pulse;
                    yield return null;
                }
                foreach (var bolt in bolts)
                    if (bolt != null) Destroy(bolt.gameObject);

                from = to;
                if (hop < maxHops - 1) yield return new WaitForSeconds(.045f);
            }

            // Brief impact flash at the first struck target.
            if (firstTarget != null)
                yield return AnimateImpact(firstTarget.position + Vector3.up * .9f, electricBlue);
        }

"""
method_marker = "        private void ShowStageSelection()";
assert method_marker in s, "BattlePrototype method insertion point missing"
if "private IEnumerator AnimateVoltChain(" not in s:
    s = s.replace(method_marker, volt_method + method_marker, 1)


# SHIP signature skill: a soft emerald restoration wave that rolls through allied units.
ship_call_old = '''                    if (active.Name == "VOLT" &&
                        visuals.TryGetValue(active, out var voltAttacker) &&
                        visuals.TryGetValue(target, out var voltVictim))
                        StartCoroutine(AnimateVoltChain(voltAttacker.transform, voltVictim.transform));
                    DealDamage(active,target,power,"unleashes "+active.Name+" skill on");'''
ship_call_new = '''                    if (active.Name == "VOLT" &&
                        visuals.TryGetValue(active, out var voltAttacker) &&
                        visuals.TryGetValue(target, out var voltVictim))
                        StartCoroutine(AnimateVoltChain(voltAttacker.transform, voltVictim.transform));
                    if (active.Name == "SHIP" &&
                        visuals.TryGetValue(active, out var shipCaster))
                        StartCoroutine(AnimateShipRenewal(shipCaster.transform));
                    DealDamage(active,target,power,"unleashes "+active.Name+" skill on");'''
assert ship_call_old in s, "Existing VOLT skill hook not found"
s = s.replace(ship_call_old, ship_call_new, 1)

ship_method = r"""
        private IEnumerator AnimateShipRenewal(Transform caster)
        {
            if (caster == null) yield break;
            var material = Resources.Load<Material>("GLIKA_RuntimeUnlit");
            if (material == null)
            {
                Debug.LogWarning("[GLIKA] SHIP restoration wave skipped: GLIKA_RuntimeUnlit is missing.");
                yield break;
            }

            Color emerald = new Color(.16f, 1f, .48f, 1f);
            Color mint = new Color(.68f, 1f, .78f, 1f);
            var allies = new List<Transform>();
            foreach (var entry in visuals)
            {
                if (entry.Key == null || entry.Value == null || !entry.Key.IsAlly) continue;
                Transform ally = entry.Value.transform;
                if (ally != null && !allies.Contains(ally)) allies.Add(ally);
            }
            if (allies.Count == 0) yield break;

            // One broad emerald pulse rolls outward from SHIP and reaches each allied position.
            Vector3 center = caster.position + Vector3.up * .12f;
            float maxRadius = .5f;
            foreach (var ally in allies)
                if (ally != null)
                    maxRadius = Mathf.Max(maxRadius, Vector3.Distance(center, ally.position) + .75f);

            var wave = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
            wave.name = "SHIP Emerald Restoration Wave";
            var waveCollider = wave.GetComponent<Collider>();
            if (waveCollider != null) Destroy(waveCollider);
            wave.transform.position = center;
            wave.transform.rotation = Quaternion.identity;
            wave.transform.localScale = new Vector3(.12f, .018f, .12f);
            var waveRenderer = wave.GetComponent<Renderer>();
            waveRenderer.sharedMaterial = material;
            var waveBlock = new MaterialPropertyBlock();
            waveBlock.SetColor("_BaseColor", emerald);
            waveBlock.SetColor("_Color", emerald);
            waveBlock.SetColor("_EmissionColor", emerald * 2.2f);
            waveRenderer.SetPropertyBlock(waveBlock);

            // A second, thinner mint ring trails the main wave for a layered healing read.
            var trail = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
            trail.name = "SHIP Mint Wave Trail";
            var trailCollider = trail.GetComponent<Collider>();
            if (trailCollider != null) Destroy(trailCollider);
            trail.transform.position = center + Vector3.up * .025f;
            trail.transform.rotation = Quaternion.identity;
            trail.transform.localScale = new Vector3(.08f, .012f, .08f);
            var trailRenderer = trail.GetComponent<Renderer>();
            trailRenderer.sharedMaterial = material;
            var trailBlock = new MaterialPropertyBlock();
            trailBlock.SetColor("_BaseColor", mint);
            trailBlock.SetColor("_Color", mint);
            trailBlock.SetColor("_EmissionColor", mint * 1.8f);
            trailRenderer.SetPropertyBlock(trailBlock);

            const float duration = .62f;
            float elapsed = 0f;
            while (elapsed < duration)
            {
                elapsed += Time.deltaTime;
                float t = Mathf.Clamp01(elapsed / duration);
                float radius = Mathf.Lerp(.12f, maxRadius, t);
                float fade = 1f - t * .72f;
                if (wave != null)
                {
                    wave.transform.position = center;
                    wave.transform.localScale = new Vector3(radius, .018f, radius);
                    var block = new MaterialPropertyBlock();
                    block.SetColor("_BaseColor", emerald * fade);
                    block.SetColor("_Color", emerald * fade);
                    block.SetColor("_EmissionColor", emerald * (2.2f * fade));
                    waveRenderer.SetPropertyBlock(block);
                }
                if (trail != null)
                {
                    float trailRadius = Mathf.Max(.08f, radius * .78f);
                    trail.transform.position = center + Vector3.up * .025f;
                    trail.transform.localScale = new Vector3(trailRadius, .012f, trailRadius);
                }
                yield return null;
            }
            if (wave != null) Destroy(wave);
            if (trail != null) Destroy(trail);

            // Brief green halo at each ally makes the wave's restorative reach clear.
            foreach (var ally in allies)
            {
                if (ally == null) continue;
                var halo = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
                halo.name = "SHIP Ally Restoration Halo";
                var haloCollider = halo.GetComponent<Collider>();
                if (haloCollider != null) Destroy(haloCollider);
                Vector3 haloCenter = ally.position + Vector3.up * .12f;
                halo.transform.position = haloCenter;
                halo.transform.localScale = new Vector3(.18f, .012f, .18f);
                var haloRenderer = halo.GetComponent<Renderer>();
                haloRenderer.sharedMaterial = material;
                var haloBlock = new MaterialPropertyBlock();
                haloBlock.SetColor("_BaseColor", mint);
                haloBlock.SetColor("_Color", mint);
                haloBlock.SetColor("_EmissionColor", mint * 2f);
                haloRenderer.SetPropertyBlock(haloBlock);

                const float haloDuration = .22f;
                float haloElapsed = 0f;
                while (haloElapsed < haloDuration)
                {
                    haloElapsed += Time.deltaTime;
                    float t = Mathf.Clamp01(haloElapsed / haloDuration);
                    if (halo != null)
                    {
                        float size = Mathf.Lerp(.18f, .92f, t);
                        halo.transform.position = ally != null ? ally.position + Vector3.up * .12f : haloCenter;
                        halo.transform.localScale = new Vector3(size, .012f, size);
                    }
                    yield return null;
                }
                if (halo != null) Destroy(halo);
            }
        }

"""
method_marker = "        private void ShowStageSelection()";
assert method_marker in s, "BattlePrototype method insertion point missing"
if "private IEnumerator AnimateShipRenewal(" not in s:
    s = s.replace(method_marker, ship_method + method_marker, 1)

# BRUM signature skill: rising stone bulwark and protective energy barrier.
brum_old = '''                    if (active.Name == "SHIP" &&
                        visuals.TryGetValue(active, out var shipCaster))
                        StartCoroutine(AnimateShipRenewal(shipCaster.transform));
                    DealDamage(active,target,power,"unleashes "+active.Name+" skill on");'''
brum_new = '''                    if (active.Name == "SHIP" &&
                        visuals.TryGetValue(active, out var shipCaster))
                        StartCoroutine(AnimateShipRenewal(shipCaster.transform));
                    if (active.Name == "BRUM" &&
                        visuals.TryGetValue(active, out var brumCaster))
                        StartCoroutine(AnimateBrumAegis(brumCaster.transform));
                    DealDamage(active,target,power,"unleashes "+active.Name+" skill on");'''
assert brum_old in s
s = s.replace(brum_old, brum_new, 1)
brum_method = r"""
        private IEnumerator AnimateBrumAegis(Transform caster)
        {
            if (caster == null) yield break;
            var material = Resources.Load<Material>("GLIKA_RuntimeUnlit");
            if (material == null) yield break;
            Color rock = new Color(.36f,.44f,.38f,1f), energy = new Color(.2f,.84f,1f,1f);
            Vector3 center = caster.position + Vector3.up*.95f;
            Vector3 forward = caster.forward; forward.y=0f; if(forward.sqrMagnitude<.01f) forward=Vector3.forward; forward.Normalize();
            Vector3 right = Vector3.Cross(Vector3.up,forward).normalized;
            var stones = new List<Transform>(); var bases = new List<Vector3>();
            for(int i=0;i<5;i++) {
                float spread=(i-2)*.34f; Vector3 p=center+right*spread+forward*.7f;
                var slab=GameObject.CreatePrimitive(PrimitiveType.Cube); slab.name="BRUM Stone Shield "+i;
                var col=slab.GetComponent<Collider>(); if(col!=null) Destroy(col);
                slab.transform.position=p-Vector3.up*1.1f; slab.transform.rotation=Quaternion.LookRotation(forward);
                slab.transform.localScale=new Vector3(.3f,1.1f,.2f);
                var rend=slab.GetComponent<Renderer>(); rend.sharedMaterial=material;
                var block=new MaterialPropertyBlock(); block.SetColor("_BaseColor",rock); block.SetColor("_Color",rock); rend.SetPropertyBlock(block);
                stones.Add(slab.transform); bases.Add(p);
            }
            float elapsed=0f; while(elapsed<.28f) { elapsed+=Time.deltaTime; float t=Mathf.Clamp01(elapsed/.28f);
                for(int i=0;i<stones.Count;i++) if(stones[i]!=null) stones[i].position=Vector3.Lerp(bases[i]-Vector3.up*1.1f,bases[i],1f-Mathf.Pow(1f-t,3f)); yield return null; }
            var ring=GameObject.CreatePrimitive(PrimitiveType.Cylinder); ring.name="BRUM Energy Barrier";
            var rc=ring.GetComponent<Collider>(); if(rc!=null) Destroy(rc); ring.transform.position=caster.position+Vector3.up*.08f; ring.transform.localScale=new Vector3(1.9f,.025f,1.9f);
            var rr=ring.GetComponent<Renderer>(); rr.sharedMaterial=material; var rb=new MaterialPropertyBlock();
            rb.SetColor("_BaseColor",energy); rb.SetColor("_Color",energy); rb.SetColor("_EmissionColor",energy*2.8f); rr.SetPropertyBlock(rb);
            var halo=GameObject.CreatePrimitive(PrimitiveType.Cylinder); halo.name="BRUM Barrier Halo";
            var hc=halo.GetComponent<Collider>(); if(hc!=null) Destroy(hc); halo.transform.position=caster.position+Vector3.up*1.1f+forward*.2f;
            halo.transform.rotation=Quaternion.Euler(90f,0f,0f); halo.transform.localScale=new Vector3(1.7f,.018f,1.7f);
            var hr=halo.GetComponent<Renderer>(); hr.sharedMaterial=material; hr.SetPropertyBlock(rb);
            elapsed=0f; while(elapsed<.75f) { elapsed+=Time.deltaTime; float pulse=.82f+Mathf.Sin(elapsed*15f)*.18f;
                if(ring!=null) ring.transform.localScale=new Vector3(1.9f*pulse,.025f,1.9f*pulse);
                if(halo!=null) halo.transform.localScale=new Vector3(1.7f*pulse,.018f,1.7f*pulse); yield return null; }
            foreach(var stone in stones) if(stone!=null) Destroy(stone.gameObject); if(ring!=null) Destroy(ring); if(halo!=null) Destroy(halo);
        }
"""
method_marker = "        private void ShowStageSelection()";
assert method_marker in s
if "private IEnumerator AnimateBrumAegis(" not in s: s = s.replace(method_marker, brum_method + method_marker, 1)
battle.write_text(s, encoding="utf-8")
# Add a hard pre-build guard so a missing or shaderless material fails before APK compilation.
android_build = root / "Assets/Editor/GlikaAndroidBuild.cs"
assert android_build.exists(), "Android build method source is missing from disposable copy"
build = android_build.read_text(encoding="utf-8")

# Ensure material assets are created synchronously before BuildPipeline starts.
if "GlikaRuntimeShaderSetup.EnsureAssets();" not in build:
    method = "        public static void BuildAndroidApk()\n        {"
    assert method in build, "Android build method marker not found"
    build = build.replace(method, method + "\n            GlikaRuntimeShaderSetup.EnsureAssets();", 1)

# Validate both Resources assets after synchronous creation.
marker = '        [MenuItem("GLIKA/Build/Android APK (ARM64)")]'
guard_method = """        private static void ValidateRuntimeMaterials()
        {
            string[] required = { "Assets/Resources/GLIKA_RuntimeLit.mat", "Assets/Resources/GLIKA_RuntimeUnlit.mat" };
            foreach (string path in required)
            {
                var material = AssetDatabase.LoadAssetAtPath<Material>(path);
                if (material == null || material.shader == null)
                    throw new BuildFailedException("[GLIKA] Missing runtime material or shader: " + path);
            }
        }

"""
assert marker in build, "Android build menu marker not found"
if "ValidateRuntimeMaterials();" not in build:
    build = build.replace(marker, guard_method + marker, 1)
    call = "            var scenes = EditorBuildSettings.scenes"
    assert call in build, "Android scene list marker not found"
    build = build.replace(call, "            ValidateRuntimeMaterials();\n" + call, 1)

android_build.write_text(build, encoding="utf-8")

# Fail fast on residual runtime material allocations or incomplete build preflight.
for target in (battle, guardian):
    code = target.read_text(encoding="utf-8")
    assert "Shader.Find(" not in code, "Runtime Shader.Find fallback remains in " + str(target)
    assert "new Material(" not in code, "Runtime material allocation remains in " + str(target)
    assert ".material" not in code, "Renderer.material instance access remains in " + str(target)

editor_code = editor.read_text(encoding="utf-8")
assert "public static void EnsureAssets()" in editor_code
assert "Universal Render Pipeline/Lit" in editor_code
assert "Universal Render Pipeline/Unlit" in editor_code
assert "throw new BuildFailedException" in editor_code

build_code = android_build.read_text(encoding="utf-8")
assert "GlikaRuntimeShaderSetup.EnsureAssets();" in build_code
assert "ValidateRuntimeMaterials();" in build_code
assert build_code.index("GlikaRuntimeShaderSetup.EnsureAssets();") < build_code.index("BuildPipeline.BuildPlayer(options)")

localization_code = loc.read_text(encoding="utf-8")
assert "Arial.ttf" not in localization_code
assert "SceneManager.sceneLoaded" in localization_code
assert "GlikaRussianLocalizationInstaller" in localization_code
assert "Regex" not in localization_code
assert "ScanInterval" not in localization_code
assert "FindObjectsByType<Text>" in localization_code
assert "keys.Sort" in localization_code
assert "ReplaceBoundedIgnoreCase" in localization_code
assert "HP " in localization_code and "ATK " in localization_code and "DEF " in localization_code
assert "INFERNO WAVE" in localization_code and "MATRIX PULSE" in localization_code
assert "LateUpdate" not in localization_code
assert "GlikaRussianLocalization.Translate(" in battle.read_text(encoding="utf-8")

print("Applied build-only fixes to the disposable Unity copy.")

# Camera-facing world-space labels, updated after camera movement each frame.
billboard = root / "Assets/_Project/Scripts/UI/GlikaNameplateBillboard.cs"
billboard.write_text("""using UnityEngine;

namespace Glika.Summoners
{
    [DisallowMultipleComponent]
    public sealed class GlikaNameplateBillboard : MonoBehaviour
    {
        private void LateUpdate()
        {
            var camera = Camera.main;
            if (camera == null) return;
            transform.rotation = Quaternion.LookRotation(-camera.transform.forward, Vector3.up);
        }
    }
}
""", encoding="utf-8")
assert "GlikaNameplateBillboard" in battle.read_text(encoding="utf-8")
assert "m_AlwaysIncludedShaders" in editor_code
