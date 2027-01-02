using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UI;

namespace Glika.Summoners
{
    /// <summary>Layout of the main menu, the battle bar and the equipment shop.</summary>
    public sealed partial class BattlePrototype
    {
        private readonly List<GameObject> menuParts = new List<GameObject>();
        private readonly List<GameObject> shopParts = new List<GameObject>();
        private readonly List<GameObject> battleParts = new List<GameObject>();
        private readonly List<GameObject> guardianTabs = new List<GameObject>();
        private RectTransform guardianStrip;
        private string shopGuardian;
        private readonly Text[] itemNames = new Text[5];
        private readonly Text[] itemPrices = new Text[5];
        private readonly Image[] itemPricePills = new Image[5];
        private Text stageChapterText, stageNameText, stageRewardText, progressText, shopGoldText;
        private RawImage stageArt;
        private int shownStage = -1, shownGold = -1, shownDone = -1;
        private readonly List<GameObject> turnOrderParts = new List<GameObject>();
        private readonly Image[] turnOrderFrames = new Image[7];
        private readonly RawImage[] turnOrderPictures = new RawImage[7];
        private readonly Text[] turnOrderCaptions = new Text[7];
        private Text turnOrderTitle, mapHintText, effectHintText;
        private readonly Button[] chapterButtons = new Button[5];
        private readonly Image[] allyFrames = new Image[5];
        private readonly RawImage[] allyPictures = new RawImage[5];
        private readonly Image[] allyHpFills = new Image[5];
        private readonly Text[] allyHpTexts = new Text[5];

        private void LayoutUi()
        {
            var root = safeAreaRoot;

            // ---- main menu ----
            Add(menuParts, GlikaUi.Label(root, "GLIKA  ПРИЗЫВАТЕЛИ", 960, 42, 860, 56, 48, Color.white));
            progressText = Add(menuParts, GlikaUi.Label(root, "", 1610, 42, 540, 48, 24, Color.white));

            Add(menuParts, GlikaUi.Label(root, "КОД РЕАЛЬНОСТИ", 960, 78, 400, 28, 18, GlikaUi.Green));
            string[] chapterNames = { "I  ПЕРВЫЙ ВЗМАХ", "II  СВОБОДНЫЕ", "III  ХРАНИТЕЛИ ЯДРА", "IV  РАЗЛОМ", "V  ПОСЛЕДНИЙ КОД" };
            for (int i = 0; i < 5; i++)
            {
                int chapter = i + 1;
                chapterButtons[i] = Add(menuParts, GlikaUi.Button(root, chapterNames[i], 220 + i * 370, 108, 350, 52, 20,
                    GlikaUi.Line, GlikaUi.Dark, () => SelectChapter(chapter)));
            }
            mapHintText = Add(menuParts, GlikaUi.Label(root, "", 960, 158, 1760, 48, 16, GlikaUi.GoldText));
            effectHintText = Add(menuParts, GlikaUi.Label(root,
                "Взлом закрывает умение на 1 ход. Перезапись снижает защиту или усиливает союзника. Глитч даёт заранее описанный эффект. Сеть усиливает отряд. Стирание — сильный завершающий удар.",
                960, 848, 1800, 40, 16, GlikaUi.Grey));

            stageArt = Add(menuParts, GlikaUi.Picture(root, "Menu/backdrop", 960, 330, 980, 250));
            var stageShade = Add(menuParts, GlikaUi.Panel(root, 960, 330, 980, 250, new Color32(0, 0, 0, 140), new Color32(0, 0, 0, 0), 0));
            stageShade.transform.SetAsFirstSibling();
            if (stageArt != null) stageArt.transform.SetAsFirstSibling();
            stageChapterText = Add(menuParts, GlikaUi.Label(root, "", 960, 248, 900, 44, 30, Color.white));
            stageNameText = Add(menuParts, GlikaUi.Label(root, "", 960, 322, 900, 72, 52, Color.white));
            stageRewardText = Add(menuParts, GlikaUi.Label(root, "", 960, 396, 900, 48, 28, GlikaUi.GoldText));
            Dress(previousStageButton, "‹", 430, 330, 110, 148, 72, GlikaUi.Line, GlikaUi.Dark);
            Dress(nextStageButton, "›", 1490, 330, 110, 148, 72, GlikaUi.Line, GlikaUi.Dark);
            Dress(startStageButton, "НАЧАТЬ БОЙ", 960, 500, 680, 100, 44, GlikaUi.Gold, GlikaUi.Bright);
            Dress(collectionButton, "ПРИЗЫВ И ЭХО", 620, 790, 540, 96, 34, GlikaUi.Line, GlikaUi.Dark);
            Dress(shopButton, "МАГАЗИН", 1300, 790, 540, 96, 34, GlikaUi.Line, GlikaUi.Dark);

            // ---- battle ----
            turnOrderTitle = Add(battleParts, GlikaUi.Label(root, "ПОРЯДОК ХОДОВ", 1100, 10, 900, 28, 18, Color.white));
            for (int i = 0; i < turnOrderFrames.Length; i++)
            {
                float x = 670 + i * 124;
                turnOrderFrames[i] = Add(battleParts, GlikaUi.Panel(root, x, 76, 116, 72, GlikaUi.Glass, GlikaUi.Line, 2));
                turnOrderFrames[i].gameObject.SetActive(false);
                turnOrderPictures[i] = Add(battleParts, GlikaUi.Picture(root, null, x, 65, 48, 48));
                turnOrderCaptions[i] = Add(battleParts, GlikaUi.Label(root, "", x + 24, 112, 108, 24, 15, Color.white));
            }

            Add(battleParts, GlikaUi.Label(root, "ОТРЯД", 430, 732, 200, 28, 18, Color.white));
            for (int i = 0; i < 5; i++)
            {
                float x = 118 + i * 148;
                allyFrames[i] = Add(battleParts, GlikaUi.Panel(root, x, 800, 136, 128, GlikaUi.Dark, GlikaUi.Line, 2));
                allyPictures[i] = Add(battleParts, GlikaUi.Picture(root, null, x, 786, 108, 92));
                allyHpFills[i] = Add(battleParts, GlikaUi.Panel(root, x, 852, 118, 12, GlikaUi.Red, GlikaUi.Line, 1));
                allyHpFills[i].type = Image.Type.Filled;
                allyHpFills[i].fillMethod = Image.FillMethod.Horizontal;
                allyHpFills[i].fillOrigin = (int)Image.OriginHorizontal.Left;
                allyHpTexts[i] = Add(battleParts, GlikaUi.Label(root, "", x, 852, 120, 22, 14, Color.white));
            }

            Dress(attackButton, "АТАКА", 980, 748, 148, 148, 28, GlikaUi.Red, GlikaUi.Dark);
            Dress(skillButton, null, 1140, 748, 148, 148, 20, GlikaUi.Gold, GlikaUi.Dark);
            Dress(ultimateButton, null, 1300, 748, 148, 148, 18, GlikaUi.Violet, GlikaUi.Dark);
            Dress(defendButton, "ЗАЩИТА", 1460, 748, 148, 148, 26, GlikaUi.Blue, GlikaUi.Dark);
            Dress(targetButton, null, 1680, 748, 148, 148, 20, GlikaUi.Line, GlikaUi.Dark);
            Dress(returnAfterBattleButton, null, 760, 822, 440, 84, 32, GlikaUi.Line, GlikaUi.Dark);
            Dress(continueButton, null, 1220, 822, 440, 84, 32, GlikaUi.Gold, GlikaUi.Bright);
            Dress(pauseButton, "II", 960, 58, 96, 76, 34, GlikaUi.Line, GlikaUi.Dark);
            GlikaUi.Style(resumeButton, GlikaUi.Gold, GlikaUi.Bright, 30);
            GlikaUi.Style(returnToCampaignButton, GlikaUi.Line, GlikaUi.Dark, 30);
            GlikaUi.Write(logText, 20, Color.white, TextAnchor.UpperLeft);
            logText.verticalOverflow = VerticalWrapMode.Truncate;
            GlikaUi.Write(combatActionHint, 28, GlikaUi.Mint, TextAnchor.MiddleCenter);
            GlikaUi.Place(combatActionHint.rectTransform, 960, 168, 1100, 46);

            // ---- shop ----
            var shopShade = Add(shopParts, GlikaUi.Fill(root, new Color(.04f, .045f, .05f, .97f), true));
            shopShade.transform.SetAsFirstSibling();
            Add(shopParts, GlikaUi.Label(root, "МАГАЗИН СНАРЯЖЕНИЯ", 960, 52, 980, 64, 46, GlikaUi.Mint));
            Add(shopParts, GlikaUi.Panel(root, 1752, 54, 284, 68, GlikaUi.Glass, GlikaUi.Gold));
            shopGoldText = Add(shopParts, GlikaUi.Label(root, "", 1752, 54, 270, 56, 30, GlikaUi.GoldText));
            Add(shopParts, GlikaUi.Label(root, "Кому надеть:", 250, 128, 280, 48, 28, Color.white));
            var view = GlikaUi.New(root, "Guardians");
            GlikaUi.Place(view, 1168, 132, 1500, 96);
            view.gameObject.AddComponent<Image>().color = new Color(0f, 0f, 0f, .01f);
            view.gameObject.AddComponent<RectMask2D>();
            guardianStrip = GlikaUi.New(view, "Strip");
            guardianStrip.anchorMin = new Vector2(0f, 0f); guardianStrip.anchorMax = new Vector2(0f, 1f);
            guardianStrip.pivot = new Vector2(0f, .5f); guardianStrip.anchoredPosition = Vector2.zero; guardianStrip.sizeDelta = Vector2.zero;
            var row = guardianStrip.gameObject.AddComponent<HorizontalLayoutGroup>();
            row.spacing = 12f; row.childControlWidth = false; row.childControlHeight = false;
            row.childForceExpandWidth = false; row.childForceExpandHeight = false;
            guardianStrip.gameObject.AddComponent<ContentSizeFitter>().horizontalFit = ContentSizeFitter.FitMode.PreferredSize;
            var slide = view.gameObject.AddComponent<ScrollRect>();
            slide.content = guardianStrip; slide.viewport = view; slide.vertical = false;
            Add(shopParts, view);
            Dress(shopCloseButton, "‹ НАЗАД", 130, 54, 220, 76, 28, GlikaUi.Line, GlikaUi.Dark);

            for (int i = 0; i < shopItemButtons.Count && i < itemNames.Length; i++)
            {
                var card = shopItemButtons[i];
                GlikaUi.Style(card, GlikaUi.Line, GlikaUi.Glass, 26);
                GlikaUi.Place((RectTransform)card.transform, 205 + i * 377, 530, 362, 660);
                var stats = card.transform.Find("Label").GetComponent<Text>();
                GlikaUi.Write(stats, 26, GlikaUi.Mint, TextAnchor.UpperCenter);
                Inside(stats.rectTransform, 430, 340, 130);
                var icon = card.transform.Find("Icon") as RectTransform;
                if (icon != null) Inside(icon, 18, 330, 330);
                itemNames[i] = GlikaUi.Label(card.transform, "", 0, 0, 0, 0, 30, Color.white);
                Inside(itemNames[i].rectTransform, 360, 350, 52);
                itemPricePills[i] = GlikaUi.Panel(card.transform, 0, 0, 0, 0, new Color32(60, 45, 8, 245), GlikaUi.Gold, 4);
                Inside(itemPricePills[i].rectTransform, 562, 322, 82);
                itemPrices[i] = GlikaUi.Label(card.transform, "", 0, 0, 0, 0, 28, Color.white);
                Inside(itemPrices[i].rectTransform, 562, 318, 82);
            }
        }

        private static T Add<T>(List<GameObject> list, T part) where T : Component
        {
            list.Add(part.gameObject);
            return part;
        }

        // a child of a shop card, measured from the card's top edge
        private static void Inside(RectTransform rect, float top, float width, float height)
        {
            rect.anchorMin = rect.anchorMax = new Vector2(.5f, 1f);
            rect.pivot = new Vector2(.5f, 1f);
            rect.anchoredPosition = new Vector2(0f, -top);
            rect.sizeDelta = new Vector2(width, height);
        }

        private static void Dress(Button button, string caption, float x, float y, float width, float height,
            int size, Color line, Color fill)
        {
            if (button == null) return;
            GlikaUi.Style(button, line, fill, size);
            GlikaUi.Place((RectTransform)button.transform, x, y, width, height);
            if (caption != null) button.GetComponentInChildren<Text>(true).text = caption;
        }

        private static void Show(List<GameObject> parts, bool visible)
        {
            for (int i = 0; i < parts.Count; i++)
                if (parts[i] != null && parts[i].activeSelf != visible) parts[i].SetActive(visible);
        }

        private static void Show(Component part, bool visible)
        {
            if (part != null && part.gameObject.activeSelf != visible) part.gameObject.SetActive(visible);
        }

        private static string MissionArt(CampaignStageDefinition stage)
        {
            if (stage == null) return "Menu/backdrop";
            switch (stage.StageNumber)
            {
                case 1: return "Menu/backdrop";
                case 2: return "Menu/arena_deepwood";
                case 3: return "Menu/arena_frozen";
                case 4: return "Menu/arena_fire";
                case 5: return "Menu/arena_void";
                default: return stage.Chapter == 2 ? "Menu/arena_emerald" : "Menu/arena_void";
            }
        }

        private void UpdateUi()
        {
            if (stageNameText == null) return;
            bool menu = !battleStarted && !shopOpen && !collectionOpen;
            bool shop = !battleStarted && shopOpen;
            Show(menuParts, menu);
            Show(shopParts, shop);
            Show(battleParts, battleStarted && !battleOver);
            Show(guardianButton, false);
            Show(collectionCloseButton, false);
            Show(stageInfoText, false);
            Show(statusText, battleStarted && battleOver);
            Show(turnText, battleStarted);
            Show(logText, battleStarted || menu);

            int gold = CampaignProgress.Current.GoldBalance;
            int done = CampaignProgress.HighestCompletedStage;
            if (menu && currentStage != null && (shownStage != currentStage.StageNumber || shownGold != gold || shownDone != done))
            {
                shownStage = currentStage.StageNumber; shownGold = gold; shownDone = done;
                stageChapterText.text = "ГЛАВА " + currentStage.Chapter + "  •  " + ChapterTitle(currentStage.Chapter) +
                    "  •  ЭТАП " + currentStage.StageNumber;
                if (mapHintText != null) mapHintText.text = "Люди живут внутри цифровой реальности, которой управляет Ядро. Оно переписывает память и историю. В мире появляется аномалия GLIKA, чей знак — бабочка. " + ChapterHint(currentStage.Chapter);
                RefreshChapterButtons();
                stageNameText.text = GlikaRussianLocalization.Translate(currentStage.Title);
                stageRewardText.text = currentStage.StageNumber <= done ? "Пройдено" :
                    "Награда: " + currentStage.GoldReward + " золота, " + currentStage.ExperienceReward + " опыта";
                progressText.text = "Уровень " + CampaignProgress.PlayerLevel + "   •   Золото " + gold + "   •   " +
                    done + " / " + CampaignCatalog.StageCount;
                if (stageArt != null)
                {
                    stageArt.texture = Resources.Load<Texture2D>(MissionArt(currentStage));
                    stageArt.enabled = stageArt.texture != null;
                    stageArt.color = Color.white;
                }
            }

            if (menu) Put(logText.rectTransform, 960, 630, 1200, 90, logText, TextAnchor.MiddleCenter);
            if (battleStarted)
            {
                Put(logText.rectTransform, 300, 168, 500, 128, logText, TextAnchor.UpperLeft);
                Put(turnText.rectTransform, 118, 58, 184, 60, turnText, TextAnchor.MiddleCenter);
                turnText.fontSize = 16;
                UpdateTurnOrderUi();
                UpdateAllyStrip();
                turnText.text = battleOver ? "Бой завершён" :
                    "Раунд " + round + (active == null ? "" : "  •  ходит " + GlikaRussianLocalization.Translate(active.Name));
                if (battleOver) Put(statusText.rectTransform, 960, 200, 1400, 90, statusText, TextAnchor.MiddleCenter);
                statusText.fontSize = 52;
            }
            if (shop) shopGoldText.text = "Золото: " + gold;
        }

        private void UpdateAllyStrip()
        {
            if (allyFrames[0] == null) return;
            for (int i = 0; i < 5; i++)
            {
                Combatant unit = i < allies.Count ? allies[i] : null;
                bool visible = unit != null;
                allyFrames[i].gameObject.SetActive(visible);
                allyPictures[i].enabled = false;
                allyHpFills[i].gameObject.SetActive(visible);
                allyHpTexts[i].text = "";
                if (!visible) continue;

                string resourceName = unit.Name != null && unit.Name.StartsWith("GLK-", StringComparison.Ordinal)
                    ? SummonService.GetCreatureName(unit.Name) : unit.Name;
                Texture2D portrait = Resources.Load<Texture2D>("Creatures/" + resourceName);
                allyPictures[i].texture = portrait;
                allyPictures[i].enabled = portrait != null;
                allyPictures[i].color = unit.Alive ? Color.white : new Color(.35f, .35f, .35f, .7f);
                float ratio = unit.MaxHp <= 0 ? 0f : Mathf.Clamp01(unit.Hp / (float)unit.MaxHp);
                allyHpFills[i].fillAmount = ratio;
                allyHpTexts[i].text = unit.Alive ? unit.Hp.ToString() : "0";
                bool acting = unit == active;
                allyFrames[i].sprite = GlikaUi.Box(acting ? new Color32(72, 54, 12, 250) : GlikaUi.Dark,
                    acting ? GlikaUi.Gold : unit.Alive ? GlikaUi.Line : GlikaUi.Grey, acting ? 5 : 3);
            }
        }

        private void UpdateTurnOrderUi()
        {
            if (turnOrderFrames[0] == null) return;
            for (int i = 0; i < turnOrderFrames.Length; i++)
            {
                Combatant unit = i < turnQueue.Count ? turnQueue[i] : null;
                bool visible = unit != null && unit.Alive;
                turnOrderFrames[i].gameObject.SetActive(visible);
                turnOrderPictures[i].enabled = false;
                turnOrderCaptions[i].text = "";
                if (!visible) continue;

                string resourceName = unit.Name != null && unit.Name.StartsWith("GLK-", StringComparison.Ordinal)
                    ? SummonService.GetCreatureName(unit.Name) : unit.Name;
                string displayName = GlikaRussianLocalization.Translate(resourceName ?? unit.Name ?? "");
                if (displayName.Length > 10) displayName = displayName.Substring(0, 9) + "…";

                Texture2D portrait = Resources.Load<Texture2D>("Creatures/" + resourceName);
                turnOrderPictures[i].texture = portrait;
                turnOrderPictures[i].enabled = portrait != null;

                bool isActive = unit == active;
                Color edge = isActive ? GlikaUi.Gold : unit.IsAlly ? GlikaUi.Line : GlikaUi.Red;
                Color fill = isActive ? new Color32(72, 54, 12, 250) :
                    unit.IsAlly ? new Color32(16, 18, 22, 238) : new Color32(58, 18, 22, 238);
                turnOrderFrames[i].sprite = GlikaUi.Box(fill, edge, isActive ? 5 : 3);
                turnOrderFrames[i].color = Color.white;
                turnOrderCaptions[i].text = displayName + "\nСКР. " + unit.Speed;
                turnOrderCaptions[i].color = isActive ? GlikaUi.GoldText : Color.white;
            }
        }

        private static void Put(RectTransform rect, float x, float y, float width, float height, Text text, TextAnchor anchor)
        {
            GlikaUi.Place(rect, x, y, width, height);
            text.alignment = anchor;
        }

        private void RefreshShopButtons()
        {
            if (itemNames[0] == null) return;
            string guardianId = ShopGuardian();
            ShowGuardianTabs(guardianId);
            var equipped = CampaignProgress.GetEquippedEquipment(guardianId);
            for (int i = 0; i < shopItemButtons.Count && i < EquipmentCatalog.Items.Count && i < itemNames.Length; i++)
            {
                var item = EquipmentCatalog.Items[i];
                bool owned = CampaignProgress.GetInventoryQuantity(item.Id) > 0;
                bool isEquipped = equipped != null && equipped.Id == item.Id;
                var other = Array.Find(CampaignProgress.Current.EquippedItems,
                    x => x != null && x.ItemId == item.Id && x.CreatureId != guardianId);
                bool poor = !owned && CampaignProgress.Current.GoldBalance < item.Cost;
                itemNames[i].text = GlikaRussianLocalization.Translate(item.Name);
                shopItemButtons[i].transform.Find("Label").GetComponent<Text>().text =
                    Line("Здоровье", item.Health) + Line("Атака", item.Attack) + Line("Защита", item.Defense) + Line("Скорость", item.Speed);
                itemPrices[i].text = isEquipped ? "НАДЕТО" : other != null ? "У ЭХА " + GlikaRussianLocalization.Translate(GuardianName(other.CreatureId)) :
                    owned ? "НАДЕТЬ" : (poor ? "МАЛО ЗОЛОТА • " : "КУПИТЬ • ") + item.Cost;
                itemPrices[i].fontSize = poor ? 22 : 28;
                itemPricePills[i].sprite = owned || isEquipped
                    ? GlikaUi.Box(GlikaUi.Bright, GlikaUi.Gold, 4)
                    : GlikaUi.Box(new Color32(60, 45, 8, 245), poor ? GlikaUi.Grey : GlikaUi.Gold, 4);
                shopItemButtons[i].interactable = !isEquipped && other == null;
            }
        }

        // the squad first, then the other summoned heroes, then the five starters
        private List<string> ShopHeroes()
        {
            var ids = new List<string>();
            for (int i = 0; i < 5; i++)
            {
                var member = SquadRosterService.GetMember(i);
                if (member != null && !ids.Contains(member.CreatureId)) ids.Add(member.CreatureId);
            }
            foreach (var owned in CollectionRosterService.GetAll())
                if (!ids.Contains(owned.CreatureId)) ids.Add(owned.CreatureId);
            foreach (var spec in PlayerRoster) ids.Add(spec.Name);
            return ids;
        }

        private string ShopGuardian()
        {
            var ids = ShopHeroes();
            if (string.IsNullOrEmpty(shopGuardian) || !ids.Contains(shopGuardian)) shopGuardian = ids[0];
            return shopGuardian;
        }

        private static string GuardianName(string id) =>
            id != null && id.StartsWith("GLK-", StringComparison.Ordinal) ? SummonService.GetCreatureName(id) : id;

        private void ShowGuardianTabs(string chosen)
        {
            foreach (var tab in guardianTabs) { tab.SetActive(false); Destroy(tab); }
            guardianTabs.Clear();
            foreach (string id in ShopHeroes())
            {
                string hero = id;
                string name = GuardianName(hero);
                var tab = GlikaUi.Button(guardianStrip, GlikaRussianLocalization.Translate(name), 0, 0, 268, 90, 26, GlikaUi.Line,
                    hero == chosen ? GlikaUi.Bright : GlikaUi.Dark, () => { shopGuardian = hero; RefreshShopButtons(); });
                var label = tab.transform.Find("Label").GetComponent<Text>();
                label.rectTransform.offsetMin = new Vector2(86f, 0f);
                var face = GlikaUi.Picture(tab.transform, "Creatures/" + name, 0, 0, 0, 0).rectTransform;
                face.anchorMin = face.anchorMax = new Vector2(0f, .5f);
                face.pivot = new Vector2(0f, .5f);
                face.anchoredPosition = new Vector2(8f, 0f);
                face.sizeDelta = new Vector2(78f, 78f);
                guardianTabs.Add(tab.gameObject);
            }
        }

        private static string Line(string name, int value)
        {
            if (value == 0) return "";
            return value > 0 ? name + " +" + value + "\n" : "<color=#ff968c>" + name + " −" + (-value) + "</color>\n";
        }

        private static string ChapterTitle(int chapter)
        {
            switch (chapter)
            {
                case 1: return "ПЕРВЫЙ ВЗМАХ";
                case 2: return "СВОБОДНЫЕ";
                case 3: return "ХРАНИТЕЛИ ЯДРА";
                case 4: return "РАЗЛОМ";
                default: return "ПОСЛЕДНИЙ КОД";
            }
        }

        private static string ChapterHint(int chapter)
        {
            switch (chapter)
            {
                case 1: return "Игрок замечает сбой и получает первое Эхо";
                case 2: return "Собирает отряд и разрушает узлы контроля";
                case 3: return "Узнаёт о правителях областей цифрового мира";
                case 4: return "Реальность распадается, появляются новые правила боя";
                default: return "Встреча с Ядром и финальный выбор";
            }
        }

        private void RefreshChapterButtons()
        {
            int unlocked = CampaignProgress.HighestUnlockedStage;
            for (int i = 0; i < chapterButtons.Length; i++)
            {
                if (chapterButtons[i] == null) continue;
                int chapter = i + 1;
                bool open = chapter == 1 || (chapter == 2 && unlocked >= 6) || (chapter == 3 && unlocked >= 11);
                bool current = currentStage != null && currentStage.Chapter == chapter;
                GlikaUi.Style(chapterButtons[i], current ? GlikaUi.Gold : GlikaUi.Line, current ? GlikaUi.Bright : GlikaUi.Dark, 20);
                chapterButtons[i].interactable = open || chapter >= 4;
            }
        }

        private void SelectChapter(int chapter)
        {
            if (battleStarted) return;
            if (chapter >= 4)
            {
                WriteLog(ChapterTitle(chapter) + ". " + ChapterHint(chapter) + ". Этапы этой главы ещё не открыты.");
                if (mapHintText != null) mapHintText.text = "Люди живут внутри цифровой реальности, которой управляет Ядро. Оно переписывает память и историю. В мире появляется аномалия GLIKA, чей знак — бабочка. " + ChapterHint(chapter);
                return;
            }
            int start = chapter == 1 ? 1 : chapter == 2 ? 6 : 11;
            int unlocked = CampaignProgress.HighestUnlockedStage;
            if (start > unlocked)
            {
                WriteLog("Сначала пройдите предыдущую главу.");
                return;
            }
            selectedStageNumber = start;
            currentStage = CampaignCatalog.GetStage(selectedStageNumber);
            shownStage = -1;
            BuildArena();
            BuildCamera();
            RefreshHud();
            UpdateStageSelectionButtons();
        }
    }
}
