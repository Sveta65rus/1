#!/usr/bin/env python3
"""Temple backdrop in the menu and in battle, shop as picture cards, battle log out of the buttons' way.

Imported at the end of ApplyCreatureArt.py.
"""
import shutil
from pathlib import Path

ROOT = Path("GLIKA-SUMMONERS-UNITY")
ART = Path(__file__).resolve().parent / "MenuArt"
BATTLE = ROOT / "Assets/_Project/Scripts/Battle/BattlePrototype.cs"

target = ROOT / "Assets/_Project/Resources/Menu"
target.mkdir(parents=True, exist_ok=True)
if (ART / "OriginalFantasy").exists():
    raise SystemExit("MenuArt: OriginalFantasy archive must not stay in the playable MenuArt folder")
pictures = sorted(path for path in ART.glob("*.jpg") if path.is_file() and "OriginalFantasy" not in path.parts)
if len(pictures) != 11:
    raise SystemExit(f"MenuArt: expected 11 pictures, found {len(pictures)}")
for picture in pictures:
    shutil.copyfile(picture, target / picture.name)

text = BATTLE.read_text(encoding="utf-8")


def replace(old, new, label):
    global text
    if text.count(old) != 1:
        raise SystemExit(f"MenuArt: expected exactly one anchor for {label}, found {text.count(old)}")
    text = text.replace(old, new, 1)


replace("        private void Update()\n        {\n", """        private Canvas backdropCanvas;
        private RawImage backdropImage;
        private string backdropScene;

        // In the menu the picture covers the empty arena; in battle it sits behind it.
        private void UpdateBackdrop()
        {
            var view = Camera.main;
            if (view == null) return;
            if (backdropCanvas == null)
            {
                var holder = new GameObject("Backdrop");
                backdropCanvas = holder.AddComponent<Canvas>();
                backdropCanvas.renderMode = RenderMode.ScreenSpaceCamera;
                backdropCanvas.sortingOrder = -100;
                var picture = new GameObject("Picture", typeof(RectTransform));
                picture.transform.SetParent(holder.transform, false);
                backdropImage = picture.AddComponent<RawImage>();
                backdropImage.raycastTarget = false;
                var fit = picture.AddComponent<AspectRatioFitter>();
                fit.aspectMode = AspectRatioFitter.AspectMode.EnvelopeParent;
                fit.aspectRatio = 1846f / 852f;
            }
            // the menu keeps the temple; every fight gets the arena of its region or of its boss
            string scene = !battleStarted || currentStage == null ? "backdrop" :
                currentStage.BossId == "CINDER_ALPHA" ? "arena_fire" :
                currentStage.BossId == "MATRIX_SOVEREIGN" ? "arena_void" :
                currentStage.ArenaId == "deepwood" ? "arena_deepwood" :
                currentStage.ArenaId == "frozen_ruins" ? "arena_frozen" : "arena_emerald";
            if (backdropScene != scene)
            {
                backdropScene = scene;
                backdropImage.texture = Resources.Load<Texture2D>("Menu/" + scene);
            }
            backdropCanvas.worldCamera = view;
            backdropCanvas.planeDistance = battleStarted ? 80f : 1f;
            float light = battleStarted ? .82f : shopOpen || collectionOpen ? .35f : .75f;
            backdropImage.color = new Color(light, light, light, 1f);
            if (logText != null) logText.gameObject.SetActive(!collectionOpen);
            if (stageInfoText != null && !battleStarted) stageInfoText.gameObject.SetActive(!shopOpen && !collectionOpen);
        }

        private void Update()
        {
            UpdateBackdrop();
""", "backdrop")

# the log used to run under the action buttons
replace('logText=MakeText(safeAreaRoot,"",new Vector2(0,0),new Vector2(0,0),new Vector2(38,34),18,TextAnchor.LowerLeft,new Color(.75f,.92f,.82f));',
        'logText=MakeText(safeAreaRoot,"",new Vector2(0,1),new Vector2(0,1),new Vector2(38,-108),18,TextAnchor.UpperLeft,new Color(.75f,.92f,.82f));', "log position")
replace("logText.rectTransform.sizeDelta = new Vector2(620,220);", "logText.rectTransform.sizeDelta = new Vector2(620,128);", "log size")

# shop: five cards with the item pictures
replace("""                MakeButton(safeAreaRoot,"",new Vector2(.50f,.66f-i*.09f),new Vector2(540,64),
                    ()=>PurchaseOrEquipItem(itemIndex),out itemButton);
""", """                MakeButton(safeAreaRoot,"",new Vector2(.12f+i*.19f,.47f),new Vector2(340,460),
                    ()=>PurchaseOrEquipItem(itemIndex),out itemButton);
                var caption = itemButton.GetComponentInChildren<Text>().rectTransform;
                caption.offsetMin = new Vector2(10f, 8f);
                caption.offsetMax = new Vector2(-10f, -292f);
                var icon = new GameObject("Icon", typeof(RectTransform));
                icon.transform.SetParent(itemButton.transform, false);
                var iconImage = icon.AddComponent<RawImage>();
                iconImage.texture = Resources.Load<Texture2D>("Menu/" + EquipmentCatalog.Items[i].Id);
                iconImage.raycastTarget = false;
                var iconRect = iconImage.rectTransform;
                iconRect.anchorMin = iconRect.anchorMax = new Vector2(.5f, 1f);
                iconRect.pivot = new Vector2(.5f, 1f);
                iconRect.anchoredPosition = new Vector2(0f, -10f);
                iconRect.sizeDelta = new Vector2(278f, 278f);
""", "shop cards")
replace("""                    "  ATK " + Signed(item.Attack) + "  DEF " + Signed(item.Defense) + "  SPD " + Signed(item.Speed));
""", """                    "  ATK " + Signed(item.Attack) + "  DEF " + Signed(item.Defense) + "  SPD " + Signed(item.Speed))
                    .Replace("  //  ", "\\n").Replace("  |  ", "\\n");
""", "card text")
replace("new Vector2(.50f,.09f),new Vector2(300,58),CycleShopGuardian", "new Vector2(.40f,.09f),new Vector2(380,70),CycleShopGuardian", "guardian button")
replace("new Vector2(.50f,.18f),new Vector2(240,54),ToggleShop", "new Vector2(.62f,.09f),new Vector2(300,70),ToggleShop", "close button")

replace('startupMessage = "STARTER REWARD: " + starter.DisplayName + " (" + starter.Rarity + ") JOINED YOUR COLLECTION.";',
        'startupMessage = "ПОДАРОК: " + starter.DisplayName + " теперь в вашей коллекции.";', "starter message")
# the painted arena replaces the flat floor, lines and pillars; the rune pads stay to mark places
replace("""            var root = new GameObject("Campaign Arena");
            arenaRoot = root.transform;
""", """            foreach (var piece in FindObjectsByType<MeshRenderer>(FindObjectsSortMode.None))
                if (!existingObjects.Contains(piece.gameObject.GetInstanceID()))
                {
                    piece.enabled = false;
                    string n = piece.gameObject.name;
                    if (n.Contains("Battlefield") || n.Contains("Rune") && !n.Contains("Summoner") && !n.Contains("Corruption") && !n.Contains("Target"))
                        piece.gameObject.SetActive(false);
                }

            var root = new GameObject("Campaign Arena");
            arenaRoot = root.transform;
""", "flat arena")
# tilted up a little so that the fighters stand on the painted floor
replace("camera.transform.rotation=Quaternion.Euler(34,0,0);", "camera.transform.rotation=Quaternion.Euler(31,0,0);", "camera")
BATTLE.write_text(text, encoding="utf-8")

# --- summon screen ------------------------------------------------------------
PANEL = ROOT / "Assets/_Project/Scripts/Summoning/CollectionRosterPanel.cs"
text = PANEL.read_text(encoding="utf-8")
# AddComponent<RectTransform>() replaces the plain Transform. `root` kept the destroyed one, so
# every control was created outside the canvas and SetVisible() did nothing: the screen was empty.
replace("""            root = panel.transform;
            var rect = panel.AddComponent<RectTransform>();
""", """            var rect = panel.AddComponent<RectTransform>();
            root = panel.transform;
""", "panel root")
# the screen was never visible, so its overlaps and English captions were never seen either
for old, new in [
    ('"GLIKA // COLLECTION"', '"ПРИЗЫВ И ГЕРОИ"'),
    ('new Vector2(.51f,.94f), new Vector2(.13f,.08f)', 'new Vector2(.49f,.90f), new Vector2(.12f,.08f)'),
    ('"RARITY", new Vector2', '"РЕДКОСТЬ", new Vector2'), ('"CLASS", new Vector2', '"КЛАСС", new Vector2'),
    ('"SORT", new Vector2', '"ПОРЯДОК", new Vector2'), ('"FAVORITES", new Vector2', '"ИЗБРАННЫЕ", new Vector2'),
    ('"NEW", new Vector2', '"НОВЫЕ", new Vector2'), ('"DUPLICATES", new Vector2', '"ПОВТОРЫ", new Vector2'),
    ('"RESET", new Vector2', '"СБРОС", new Vector2'), ('"CLOSE", new Vector2', '"ЗАКРЫТЬ", new Vector2'),
    ('new Vector2(.58f,.48f); previewRect.anchorMax = new Vector2(.96f,.80f)', 'new Vector2(.58f,.58f); previewRect.anchorMax = new Vector2(.96f,.81f)'),
    ('new Vector2(.53f,.22f), new Vector2(.43f,.25f), 18, TextAnchor.UpperLeft);', 'new Vector2(.53f,.29f), new Vector2(.44f,.28f), 17, TextAnchor.UpperLeft);\n            detailText.resizeTextForBestFit = true; detailText.resizeTextMinSize = 10; detailText.resizeTextMaxSize = 17;\n            detailText.verticalOverflow = VerticalWrapMode.Truncate;'),
    ('"ADD TO EMPTY SLOT", new Vector2(.74f,.20f), new Vector2(280,54)', '"В ОТРЯД", new Vector2(.64f,.235f), new Vector2(320,50)'),
    ('"DESELECT / CLEAR SLOT", new Vector2(.74f,.32f), new Vector2(300,48)', '"СНЯТЬ ВЫБОР", new Vector2(.85f,.165f), new Vector2(320,50)'),
    ('"FAVORITE / UNFAVORITE", new Vector2(.75f,.27f), new Vector2(300,48)', '"В ИЗБРАННОЕ", new Vector2(.64f,.165f), new Vector2(320,50)'),
    ('"UPGRADE WITH SHARDS", new Vector2(.75f,.39f), new Vector2(300,48)', '"УЛУЧШИТЬ ЗА ОСКОЛКИ", new Vector2(.85f,.235f), new Vector2(320,50)'),
    ('new Vector2(.57f+i*.085f,.10f)', 'new Vector2(.57f+i*.088f,.075f)'),
    ('"SLOT "+(i+1)+": EMPTY", new Vector2', '"МЕСТО "+(i+1), new Vector2'),
    ('string caption=member==null ? "SLOT "+(i+1)+": EMPTY" : "SLOT "+(i+1)+": "+', 'string caption=member==null ? "МЕСТО "+(i+1) : '),
    ('shardsText.text = "SHARDS: " + ', 'shardsText.text = "ОСКОЛКИ: " + '),
]:
    replace(old, new, old)
start = text.find('            filterText.text = "RARITY: "')
end = text.find("            foreach(var row in rows)", start)
if start < 0 or end < 0:
    raise SystemExit("MenuArt: filter line not found")
text = text[:start] + """            filterText.text = "Редкость: "+(rarityFilter==""?"все":rarityFilter)+"   Класс: "+(classFilter==""?"все":classFilter)+
                (favoritesOnly?"   только избранные":"")+(newOnly?"   только новые":"")+(duplicatesOnly?"   только повторы":"");
""" + text[end:]
PANEL.write_text(text, encoding="utf-8")
print("Installed menu backdrop and shop pictures.")

# --- remaining English: skills, rarities, classes, battle messages -------------
SCRIPTS = ROOT / "Assets/_Project/Scripts"
NEW_PHRASES = """            ["Ally selected: "]="Выбран союзник: ",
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
"""
T = "GlikaRussianLocalization.Translate"


def patch(relative, pairs):
    global text
    path = SCRIPTS / relative
    text = path.read_text(encoding="utf-8")
    for old, new in pairs:
        replace(old, new, old)
    path.write_text(text, encoding="utf-8")


patch("UI/GlikaRussianLocalization.cs", [('            ["CHANGE"]="СМЕНИТЬ",\n', '            ["CHANGE"]="СМЕНИТЬ",\n' + NEW_PHRASES)])

# the creature card; the English "draft" note from the data file is not for players
text = (SCRIPTS / "Summoning/SummonService.cs").read_text(encoding="utf-8")
start = text.find('                return creature.name+"  //  "+creature.rarity')
end = text.find("creature.lore;", start)
if start < 0 or end < 0:
    raise SystemExit("MenuArt: creature card not found")
text = text[:start] + """                return creature.name+"  //  "+T(creature.rarity)+"\\nКласс: "+T(creature.@class)+
                    "\\nСтихия: "+T(creature.element)+"\\nЗдоровье: "+stats.hp+"   Атака: "+stats.attack+"   Защита: "+stats.defense+"   Скорость: "+stats.speed+
                    "\\n\\nУмение: "+T(skill.name)+"\\n"+T(skill.effect)+"  |  сила "+skill.power+"  |  перезарядка "+skill.cooldownTurns+
                    "\\nЦель: "+T(skill.targetRule);""".replace("T(", T + "(") + text[end + len("creature.lore;"):]
(SCRIPTS / "Summoning/SummonService.cs").write_text(text, encoding="utf-8")

panel = (SCRIPTS / "Summoning/CollectionRosterPanel.cs").read_text(encoding="utf-8")
for field in ("result.Rarity", "result.Faction", "result.Class", "result.Element", "SummonService.GetCreatureRarity(creatureId) +"):
    bare = field.rstrip(" +")
    panel = panel.replace('+ ' + field, '+ ' + T + '(' + bare + ')' + (" +" if field.endswith("+") else ""))
panel = panel.replace('(unlocked ? "◆ " : "◈ LOCKED  ") + name', '(unlocked ? "◆ " : "◈ ") + name')
panel = panel.replace('"??? // " + SummonService.GetCreatureRarity(creatureId)', '"??? // " + ' + T + '(SummonService.GetCreatureRarity(creatureId))')
panel = panel.replace('"  //  " + SummonService.GetCreatureRarity(creatureId) +', '"  //  " + ' + T + '(SummonService.GetCreatureRarity(creatureId)) +')
panel = panel.replace('(rarityFilter==""?"все":rarityFilter)', '(rarityFilter==""?"все":' + T + '(rarityFilter))')
panel = panel.replace('(classFilter==""?"все":classFilter)', '(classFilter==""?"все":' + T + '(classFilter))')
(SCRIPTS / "Summoning/CollectionRosterPanel.cs").write_text(panel, encoding="utf-8")

patch("Summoning/GlikaSummonCinematicOverlay.cs", [('result.Rarity.ToUpperInvariant() + "  //  SUMMONED"', T + '(result.Rarity).ToUpperInvariant() + "  //  ПРИЗВАН"')])
print("Added Russian names for skills, rarities and classes.")

# --- after the first video from the phone --------------------------------------
# battle: bigger fighters, closer camera, readable texts
patch("Battle/GuardianVisualFactory.cs", [
    ("Standee(root.transform, art, enemy);\n                root.transform.localScale = Vector3.one * (boss ? 1.72f : 1.52f);",
     "Standee(root.transform, art, enemy);\n                root.transform.localScale = Vector3.one * (boss ? 2.3f : 2.1f);"),
])
patch("Battle/BattlePrototype.cs", [
    ("camera.fieldOfView=42;", "camera.fieldOfView=37;"),
    ("camera.transform.rotation=Quaternion.Euler(31,0,0);", "camera.transform.rotation=Quaternion.Euler(32,0,0);"),
    ("return lane % 2 == 0 ? 3.4f : 5.5f;", "return lane % 2 == 0 ? 2.5f : 5.4f;"),
    ("label.transform.localPosition=new Vector3(0,2.0f,0);", "label.transform.localPosition=new Vector3(0,2.7f,0);"),
    ('new Vector2(.5f,.235f),new Vector2(.5f,.235f),Vector2.zero,24', 'new Vector2(.5f,.81f),new Vector2(.5f,.81f),Vector2.zero,28'),
    ('logText=MakeText(safeAreaRoot,"",new Vector2(0,1),new Vector2(0,1),new Vector2(38,-108),18,', 'logText=MakeText(safeAreaRoot,"",new Vector2(0,1),new Vector2(0,1),new Vector2(38,-108),23,'),
    ("if(lines.Length>5)logText.text=string.Join(\"\\n\",lines.Take(5));", "if(lines.Length>3)logText.text=string.Join(\"\\n\",lines.Take(3));"),
    ("text.text=GlikaRussianLocalization.Translate(value);text.fontSize=size;text.alignment=alignment;text.color=color;return text;",
     "text.text=GlikaRussianLocalization.Translate(value);text.fontSize=size;text.alignment=alignment;text.color=color;\n            var edge=go.AddComponent<Outline>();edge.effectColor=new Color(0f,0f,0f,.9f);edge.effectDistance=new Vector2(2f,-2f);return text;"),
    ('Translate("GLIKA  //  SUMMONERS     "+stageLabel)', 'Translate(stageLabel)'),
    ("            if (logText != null) logText.gameObject.SetActive(!collectionOpen);\n",
     "            if (logText != null) logText.gameObject.SetActive(!collectionOpen);\n            if (statusText != null) statusText.gameObject.SetActive(!collectionOpen);\n            if (turnText != null) turnText.gameObject.SetActive(!collectionOpen);\n"),
    ('WriteLog(target.Name + " is " + stateName + " for " + appliedDuration +\n                (appliedDuration == 1 ? " turn." : " turns."));',
     'WriteLog(target.Name + (freeze ? ": заморозка" : ": оглушение") + ", ходов: " + appliedDuration + ".");'),
    ('WriteLog(enemyTarget.Name + " is burning for " + enemyTarget.BurnTurns + " turns.");', 'WriteLog(enemyTarget.Name + ": горит, ходов: " + enemyTarget.BurnTurns + ".");'),
    ('WriteLog(enemyTarget.Name+" is burning for "+durationTurns+" turns ("+enemyTarget.BurnDamage+" damage per tick).");',
     'WriteLog(enemyTarget.Name+": горит, ходов: "+durationTurns+", урон за ход: "+enemyTarget.BurnDamage+".");'),
])
patch("UI/GlikaRussianLocalization.cs", [
    ('            ["CHANGE"]="СМЕНИТЬ",\n', '            ["CHANGE"]="СМЕНИТЬ",\n            ["LVL "]="УР. ",\n            [" XP"]=" ОПЫТА",\n'),
])

# summon screen: the list rows had no height (nothing to read or tap) and the text was tiny
patch("Summoning/CollectionRosterPanel.cs", [
    ("                rows.Add(button.gameObject);\n", """                var size = button.gameObject.AddComponent<LayoutElement>();
                size.minHeight = size.preferredHeight = 92f;
                var rowText = button.transform.Find("Label").GetComponent<Text>();
                rowText.rectTransform.offsetMin = new Vector2(100f, 0f);
                rowText.alignment = TextAnchor.MiddleLeft;
                if (thumb != null) thumb.rectTransform.sizeDelta = new Vector2(84f, 84f);
                rows.Add(button.gameObject);
"""),
    ("text.text=value;text.fontSize=fontSize;", "text.text=value;text.fontSize=fontSize+6;"),
    ("text.text=caption;text.fontSize=17;", "text.text=caption;text.fontSize=23;"),
    ("detailText.resizeTextMaxSize = 17;", "detailText.resizeTextMaxSize = 25;"),
])

# the reveal showed only rings: show the hero who came
patch("Summoning/GlikaSummonCinematicOverlay.cs", [
    ("private float duration = 2.35f;", "private float duration = 3.4f;"),
    ("            coreImage.raycastTarget = false;\n", """            coreImage.raycastTarget = false;

            var art = Resources.Load<Texture2D>("Creatures/" + result.DisplayName);
            if (art != null)
            {
                core.sizeDelta = new Vector2(560f, 560f);
                coreImage.enabled = false;
                var hero = new GameObject("Hero", typeof(RectTransform));
                hero.transform.SetParent(core, false);
                var picture = hero.AddComponent<RawImage>();
                picture.texture = art;
                picture.raycastTarget = false;
                var frame = picture.rectTransform;
                frame.anchorMin = Vector2.zero; frame.anchorMax = Vector2.one;
                frame.offsetMin = Vector2.zero; frame.offsetMax = Vector2.zero;
            }
"""),
])
print("Applied the fixes from the phone video.")

# closer battle camera so painted Matrix arenas and standees read as one scene
battle_camera = BATTLE.read_text(encoding="utf-8")
for old, new in (
    ("camera.transform.position=new Vector3(0,10.8f,-14.2f);", "camera.transform.position=new Vector3(0,9.15f,-13.1f);"),
    ("camera.transform.position=new Vector3(0,8.6f,-12.8f);", "camera.transform.position=new Vector3(0,9.15f,-13.1f);"),
    ("camera.transform.rotation=Quaternion.Euler(32,0,0);", "camera.transform.rotation=Quaternion.Euler(24,0,0);"),
    ("camera.transform.rotation=Quaternion.Euler(26,0,0);", "camera.transform.rotation=Quaternion.Euler(24,0,0);"),
    ("camera.fieldOfView=37;", "camera.fieldOfView=38;"),
    ("camera.fieldOfView=36;", "camera.fieldOfView=38;"),
):
    if old in battle_camera:
        battle_camera = battle_camera.replace(old, new, 1)
BATTLE.write_text(battle_camera, encoding="utf-8")

import runpy
runpy.run_path(str(Path(__file__).resolve().parent / "ApplyUiRedesign.py"), run_name="__main__")
