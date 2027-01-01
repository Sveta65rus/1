using System;
using System.Collections.Generic;
using System.Linq;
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
        private int shownStage = -1, shownGold = -1, shownDone = -1;
        private readonly List<GameObject> turnOrderParts = new List<GameObject>();
        private readonly Image[] turnOrderFrames = new Image[10];
        private readonly RawImage[] turnOrderPictures = new RawImage[10];
        private readonly Text[] turnOrderCaptions = new Text[10];
        private readonly Image[] turnOrderGaugeFills = new Image[10];
        private Text turnOrderTitle;

        private void LayoutUi()
        {
            var root = safeAreaRoot;

            // ---- main menu ----
            Add(menuParts, GlikaUi.Label(root, "GLIKA  ПРИЗЫВАТЕЛИ", 960, 70, 800, 90, 58, GlikaUi.Mint));
            Add(menuParts, GlikaUi.Panel(root, 1610, 61, 560, 70, GlikaUi.Glass, GlikaUi.Green));
            progressText = Add(menuParts, GlikaUi.Label(root, "", 1610, 61, 540, 60, 26, Color.white));
            var stageBox = Add(menuParts, GlikaUi.Panel(root, 960, 285, 800, 230, GlikaUi.Glass, GlikaUi.Green));
            stageBox.transform.SetAsFirstSibling();
            stageChapterText = Add(menuParts, GlikaUi.Label(root, "", 960, 222, 540, 50, 30, GlikaUi.Mint));
            stageNameText = Add(menuParts, GlikaUi.Label(root, "", 960, 285, 540, 70, 46, Color.white));
            stageRewardText = Add(menuParts, GlikaUi.Label(root, "", 960, 352, 540, 50, 26, GlikaUi.GoldText));
            Dress(previousStageButton, "‹", 640, 285, 100, 150, 70, GlikaUi.Green, GlikaUi.Dark);
            Dress(nextStageButton, "›", 1280, 285, 100, 150, 70, GlikaUi.Green, GlikaUi.Dark);
            Dress(startStageButton, "НАЧАТЬ БОЙ", 960, 500, 640, 120, 50, GlikaUi.Green, GlikaUi.Bright);
            Dress(collectionButton, "ПРИЗЫВ И ГЕРОИ", 650, 780, 520, 104, 34, GlikaUi.Green, GlikaUi.Dark);
            Dress(shopButton, "МАГАЗИН", 1270, 780, 520, 104, 34, GlikaUi.Green, GlikaUi.Dark);

            // ---- battle ----
            var bar = Add(battleParts, GlikaUi.Panel(root, 960, 822, 1630, 104, GlikaUi.Glass, GlikaUi.Green));
            // Summoners-style turn queue: the actual speed-sorted queue, not a decorative estimate.
            var orderPanel = Add(battleParts, GlikaUi.Panel(root, 1160, 62, 960, 104, GlikaUi.Glass, GlikaUi.Green));
            orderPanel.transform.SetAsFirstSibling();
            turnOrderTitle = Add(battleParts, GlikaUi.Label(root, "ШКАЛА ХОДОВ • ПОРЯДОК", 1160, 10, 960, 28, 18, GlikaUi.Mint));
            for (int i = 0; i < turnOrderFrames.Length; i++)
            {
                float x = 730 + i * 88;
                turnOrderFrames[i] = Add(battleParts, GlikaUi.Panel(root, x, 76, 82, 72, GlikaUi.Glass, GlikaUi.Green, 3));
                turnOrderFrames[i].gameObject.SetActive(false);
                turnOrderPictures[i] = Add(battleParts, GlikaUi.Picture(root, null, x, 65, 36, 36));
                turnOrderCaptions[i] = Add(battleParts, GlikaUi.Label(root, "", x + 16, 108, 78, 38, 10, Color.white));
                turnOrderGaugeFills[i] = Add(battleParts, GlikaUi.Panel(root, x, 146, 70, 7, GlikaUi.Bright, GlikaUi.Green, 1));
                turnOrderGaugeFills[i].type = Image.Type.Filled;
                turnOrderGaugeFills[i].fillMethod = Image.FillMethod.Horizontal;
                turnOrderGaugeFills[i].fillOrigin = (int)Image.OriginHorizontal.Left;
                turnOrderGaugeFills[i].fillAmount = 0f;
            }
            var log = Add(battleParts, GlikaUi.Panel(root, 332, 117, 620, 190, GlikaUi.Glass, GlikaUi.Green));
            var turn = Add(battleParts, GlikaUi.Panel(root, 1550, 62, 700, 82, GlikaUi.Glass, GlikaUi.Green));
            turn.transform.SetAsFirstSibling(); log.transform.SetAsFirstSibling(); bar.transform.SetAsFirstSibling();
            Dress(attackButton, "АТАКА", 256, 822, 250, 80, 26, GlikaUi.Red, GlikaUi.Dark);
            Dress(skillButton, null, 512, 822, 250, 80, 20, GlikaUi.Gold, GlikaUi.Dark);
            Dress(ultimateButton, null, 768, 822, 250, 80, 20, GlikaUi.Violet, GlikaUi.Dark);
            Dress(defendButton, "ЗАЩИТА", 1024, 822, 250, 80, 26, GlikaUi.Blue, GlikaUi.Dark);
            Dress(autoButton, null, 1217, 822, 120, 80, 20, GlikaUi.Green, GlikaUi.Dark);
            Dress(speedButton, null, 1343, 822, 120, 80, 28, GlikaUi.Gold, GlikaUi.Dark);
            Dress(targetButton, null, 1536, 822, 250, 80, 20, GlikaUi.Green, GlikaUi.Dark);
            Dress(returnAfterBattleButton, null, 760, 822, 440, 84, 32, GlikaUi.Green, GlikaUi.Dark);
            Dress(continueButton, null, 1220, 822, 440, 84, 32, GlikaUi.Green, GlikaUi.Bright);
            Dress(pauseButton, "II", 1840, 160, 96, 76, 34, GlikaUi.Green, GlikaUi.Dark);
            GlikaUi.Style(resumeButton, GlikaUi.Green, GlikaUi.Bright, 30);
            GlikaUi.Style(returnToCampaignButton, GlikaUi.Green, GlikaUi.Dark, 30);
            GlikaUi.Write(logText, 20, Color.white, TextAnchor.UpperLeft);
            logText.verticalOverflow = VerticalWrapMode.Truncate;
            GlikaUi.Write(combatActionHint, 28, GlikaUi.Mint, TextAnchor.MiddleCenter);
            GlikaUi.Place(combatActionHint.rectTransform, 960, 145, 1100, 50);

            // ---- shop ----
            Add(shopParts, GlikaUi.Label(root, "МАГАЗИН СНАРЯЖЕНИЯ", 960, 58, 900, 70, 44, GlikaUi.Mint));
            Add(shopParts, GlikaUi.Panel(root, 1752, 60, 284, 72, GlikaUi.Glass, GlikaUi.Gold));
            shopGoldText = Add(shopParts, GlikaUi.Label(root, "", 1752, 60, 270, 60, 32, GlikaUi.GoldText));
            Add(shopParts, GlikaUi.Label(root, "Кому надеть:", 260, 155, 300, 60, 30, Color.white));
            var view = GlikaUi.New(root, "Guardians");
            GlikaUi.Place(view, 1158, 155, 1476, 88);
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
            Dress(shopCloseButton, "‹ НАЗАД", 130, 60, 210, 76, 28, GlikaUi.Green, GlikaUi.Dark);

            for (int i = 0; i < shopItemButtons.Count && i < itemNames.Length; i++)
            {
                var card = shopItemButtons[i];
                GlikaUi.Style(card, GlikaUi.Green, GlikaUi.Glass, 26);
                GlikaUi.Place((RectTransform)card.transform, 205 + i * 377, 543, 362, 646);
                var stats = card.transform.Find("Label").GetComponent<Text>();
                GlikaUi.Write(stats, 27, GlikaUi.Mint, TextAnchor.UpperCenter);
                Inside(stats.rectTransform, 415, 340, 135);
                var icon = card.transform.Find("Icon") as RectTransform;
                if (icon != null) Inside(icon, 20, 322, 322);
                itemNames[i] = GlikaUi.Label(card.transform, "", 0, 0, 0, 0, 30, Color.white);
                Inside(itemNames[i].rectTransform, 355, 350, 50);
                itemPricePills[i] = GlikaUi.Panel(card.transform, 0, 0, 0, 0, new Color32(60, 45, 8, 245), GlikaUi.Gold, 4);
                Inside(itemPricePills[i].rectTransform, 548, 322, 82);
                itemPrices[i] = GlikaUi.Label(card.transform, "", 0, 0, 0, 0, 28, Color.white);
                Inside(itemPrices[i].rectTransform, 548, 318, 82);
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
                stageChapterText.text = "ГЛАВА " + currentStage.Chapter + "  •  ЭТАП " + currentStage.StageNumber;
                stageNameText.text = GlikaRussianLocalization.Translate(currentStage.Title);
                stageRewardText.text = currentStage.StageNumber <= done ? "Пройдено" :
                    "Награда: " + currentStage.GoldReward + " золота, " + currentStage.ExperienceReward + " опыта";
                progressText.text = "Уровень " + CampaignProgress.PlayerLevel + "   •   Золото " + gold + "   •   " +
                    done + " / " + CampaignCatalog.StageCount;
            }

            if (menu) Put(logText.rectTransform, 960, 630, 1200, 110, logText, TextAnchor.MiddleCenter);
            if (battleStarted)
            {
                Put(logText.rectTransform, 332, 117, 584, 168, logText, TextAnchor.UpperLeft);
                Put(turnText.rectTransform, 1740, 62, 360, 66, turnText, TextAnchor.MiddleCenter);
                turnText.fontSize = 20;
                UpdateTurnOrderUi();
                turnText.text = battleOver ? "Бой завершён" :
                    "ХОД " + round + (active == null ? "" : "  •  ходит " + GlikaRussianLocalization.Translate(active.Name));
                if (battleOver) Put(statusText.rectTransform, 960, 200, 1400, 90, statusText, TextAnchor.MiddleCenter);
                statusText.fontSize = 52;
            }
            if (shop) shopGoldText.text = "Золото: " + gold;
        }

        private void UpdateTurnOrderUi()
        {
            if (turnOrderFrames[0] == null) return;
            var ordered = allies.Concat(enemies).Where(x => x.Alive)
                .OrderByDescending(x => x == active)
                .ThenBy(x => Mathf.Max(0f, 100f - x.AtbGauge) / Mathf.Max(1, x.Speed))
                .ThenByDescending(x => x.Speed)
                .ThenBy(x => x.IsAlly ? 0 : 1)
                .Take(turnOrderFrames.Length)
                .ToList();

            for (int i = 0; i < turnOrderFrames.Length; i++)
            {
                Combatant unit = i < ordered.Count ? ordered[i] : null;
                bool visible = unit != null;
                turnOrderFrames[i].gameObject.SetActive(visible);
                turnOrderPictures[i].enabled = false;
                turnOrderCaptions[i].text = "";
                turnOrderGaugeFills[i].gameObject.SetActive(visible);
                if (!visible) continue;

                string resourceName = unit.Name != null && unit.Name.StartsWith("GLK-", StringComparison.Ordinal)
                    ? SummonService.GetCreatureName(unit.Name) : unit.Name;
                string displayName = GlikaRussianLocalization.Translate(resourceName ?? unit.Name ?? "");
                if (displayName.Length > 10) displayName = displayName.Substring(0, 9) + "…";

                Texture2D portrait = Resources.Load<Texture2D>("Creatures/" + resourceName);
                turnOrderPictures[i].texture = portrait;
                turnOrderPictures[i].enabled = portrait != null;

                bool isActive = unit == active;
                Color edge = isActive ? GlikaUi.Gold : unit.IsAlly ? GlikaUi.Green : GlikaUi.Red;
                Color fill = isActive ? new Color32(72, 54, 12, 250) :
                    unit.IsAlly ? new Color32(8, 48, 28, 238) : new Color32(58, 18, 22, 238);
                turnOrderFrames[i].sprite = GlikaUi.Box(fill, edge, isActive ? 5 : 3);
                turnOrderFrames[i].color = Color.white;
                turnOrderCaptions[i].text = displayName + "\nСКР. " + unit.Speed + " • ATB " +
                    Mathf.RoundToInt(unit.AtbGauge) + "%";
                turnOrderCaptions[i].color = isActive ? GlikaUi.GoldText : Color.white;
                turnOrderGaugeFills[i].fillAmount = Mathf.Clamp01(unit.AtbGauge / 100f);
                turnOrderGaugeFills[i].color = isActive ? GlikaUi.GoldText :
                    unit.IsAlly ? GlikaUi.Bright : GlikaUi.Red;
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
                itemPrices[i].text = isEquipped ? "НАДЕТО" : other != null ? "У ГЕРОЯ " + GlikaRussianLocalization.Translate(GuardianName(other.CreatureId)) :
                    owned ? "НАДЕТЬ" : (poor ? "МАЛО ЗОЛОТА • " : "КУПИТЬ • ") + item.Cost;
                itemPrices[i].fontSize = poor ? 24 : 28;
                itemPricePills[i].sprite = owned || isEquipped
                    ? GlikaUi.Box(GlikaUi.Bright, GlikaUi.Green, 4)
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
                var tab = GlikaUi.Button(guardianStrip, GlikaRussianLocalization.Translate(name), 0, 0, 250, 86, 28, GlikaUi.Green,
                    hero == chosen ? GlikaUi.Bright : GlikaUi.Dark, () => { shopGuardian = hero; RefreshShopButtons(); });
                var label = tab.transform.Find("Label").GetComponent<Text>();
                label.rectTransform.offsetMin = new Vector2(78f, 0f);
                var face = GlikaUi.Picture(tab.transform, "Creatures/" + name, 0, 0, 0, 0).rectTransform;
                face.anchorMin = face.anchorMax = new Vector2(0f, .5f);
                face.pivot = new Vector2(0f, .5f);
                face.anchoredPosition = new Vector2(6f, 0f);
                face.sizeDelta = new Vector2(76f, 76f);
                guardianTabs.Add(tab.gameObject);
            }
        }

        private static string Line(string name, int value)
        {
            if (value == 0) return "";
            return value > 0 ? name + " +" + value + "\n" : "<color=#ff968c>" + name + " −" + (-value) + "</color>\n";
        }
    }
}
