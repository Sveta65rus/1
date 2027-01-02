using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using UnityEngine.UI;

namespace Glika.Summoners
{
    /// <summary>Summoning, hero cards and the five-place squad on one screen.</summary>
    public sealed class CollectionRosterPanel : MonoBehaviour
    {
        private static readonly string[] Rarities = { "", "Common", "Uncommon", "Rare", "Epic", "Legendary" };
        private static readonly string[] Classes = { "", "Атака", "Защита", "Поддержка", "Контроль" };
        private static readonly string[] Starters = { "IGNIS", "SHIP", "BRUM", "FROST", "VOLT" };

        private RectTransform root, grid;
        private Text countText, heroName, heroKind, heroStats, heroSkill, squadTitle, message;
        private RawImage heroPicture;
        private Button rarityButton, classButton, ownedButton, addButton, upgradeButton;
        private readonly Button[] summonButtons = new Button[3];
        private readonly Button[] squadSlots = new Button[5];
        private readonly RawImage[] squadPictures = new RawImage[5];
        private readonly List<GameObject> cards = new List<GameObject>();
        private string selectedId, rarityFilter = "", classFilter = "";
        private bool ownedOnly;
        private RectTransform runeOverlay;
        private Text runeHeader, runeSummary, runeMessage;
        private string runeOwnerInstanceId;
        private readonly Button[] runeEquipButtons = new Button[6];
        private readonly Button[] runeBuyButtons = new Button[6];
        private readonly Button[] runeRemoveButtons = new Button[6];
        private readonly Button[] runeUpgradeButtons = new Button[6];
        private readonly int[] runeShopIndices = new int[6];

        public void Initialize(Transform parent, Action close)
        {
            var panel = new GameObject("GLIKA Heroes");
            panel.transform.SetParent(parent, false);
            root = panel.AddComponent<RectTransform>();   // take the transform only after this: it replaces the old one
            root.anchorMin = Vector2.zero; root.anchorMax = Vector2.one;
            root.offsetMin = Vector2.zero; root.offsetMax = Vector2.zero;
            GlikaUi.Fill(root, new Color(.04f, .045f, .05f, .98f), true);

            GlikaUi.Button(root, "‹ НАЗАД", 130, 50, 220, 76, 28, GlikaUi.Line, GlikaUi.Dark, () => close?.Invoke());
            GlikaUi.Label(root, "ПРИЗЫВ И ЭХО", 960, 50, 800, 64, 46, Color.white);
            countText = GlikaUi.Label(root, "", 1648, 50, 480, 56, 26, GlikaUi.GoldText);

            string[] scrolls = { "BASIC", "RARE", "LEGENDARY" };
            Color[] lines = { GlikaUi.Line, GlikaUi.Blue, GlikaUi.Gold };
            Color[] fills = { GlikaUi.Bright, new Color32(14, 34, 58, 245), new Color32(60, 45, 8, 245) };
            for (int i = 0; i < 3; i++)
            {
                string id = scrolls[i];
                summonButtons[i] = GlikaUi.Button(root, "", 430 + i * 530, 148, 500, 112, 34, lines[i], fills[i], () => Summon(id));
            }

            rarityButton = GlikaUi.Button(root, "", 170, 248, 290, 64, 24, GlikaUi.Line, GlikaUi.Dark,
                () => { rarityFilter = Next(Rarities, rarityFilter); Refresh(); });
            classButton = GlikaUi.Button(root, "", 480, 248, 290, 64, 24, GlikaUi.Line, GlikaUi.Dark,
                () => { classFilter = Next(Classes, classFilter); Refresh(); });
            ownedButton = GlikaUi.Button(root, "ТОЛЬКО МОИ", 790, 248, 290, 64, 24, GlikaUi.Line, GlikaUi.Dark,
                () => { ownedOnly = !ownedOnly; Refresh(); });

            // hero cards, scrollable
            var view = GlikaUi.New(root, "Heroes");
            GlikaUi.Place(view, 562, 500, 1076, 420);
            var hit = view.gameObject.AddComponent<Image>();
            hit.color = new Color(0f, 0f, 0f, .01f);
            view.gameObject.AddComponent<RectMask2D>();
            grid = GlikaUi.New(view, "Grid");
            grid.anchorMin = new Vector2(0f, 1f); grid.anchorMax = new Vector2(1f, 1f);
            grid.pivot = new Vector2(.5f, 1f); grid.anchoredPosition = Vector2.zero; grid.sizeDelta = Vector2.zero;
            var layout = grid.gameObject.AddComponent<GridLayoutGroup>();
            layout.cellSize = new Vector2(202, 246); layout.spacing = new Vector2(12, 12);
            layout.constraint = GridLayoutGroup.Constraint.FixedColumnCount; layout.constraintCount = 5;
            grid.gameObject.AddComponent<ContentSizeFitter>().verticalFit = ContentSizeFitter.FitMode.PreferredSize;
            var scroll = view.gameObject.AddComponent<ScrollRect>();
            scroll.content = grid; scroll.viewport = view; scroll.horizontal = false;

            // the chosen hero
            heroPicture = GlikaUi.Picture(root, null, 1288, 455, 380, 380);
            heroName = GlikaUi.Label(root, "", 1688, 330, 390, 52, 40, Color.white, TextAnchor.MiddleLeft);
            heroKind = GlikaUi.Label(root, "", 1688, 388, 390, 48, 24, Color.white, TextAnchor.MiddleLeft);
            heroStats = GlikaUi.Label(root, "", 1688, 530, 390, 210, 24, Color.white, TextAnchor.UpperLeft);
            heroSkill = GlikaUi.Label(root, "", 1508, 640, 730, 48, 22, GlikaUi.GoldText);
            addButton = GlikaUi.Button(root, "В ОТРЯД", 1260, 688, 230, 64, 26, GlikaUi.Gold, GlikaUi.Bright, ToggleSquad);
            upgradeButton = GlikaUi.Button(root, "УЛУЧШИТЬ", 1515, 688, 230, 64, 24, GlikaUi.Line, GlikaUi.Dark, Upgrade);
            GlikaUi.Button(root, "РУНЫ", 1770, 688, 230, 64, 26, GlikaUi.Gold, GlikaUi.Dark, OpenRunes);
            BuildRuneOverlay();

            // squad and summoning
            squadTitle = GlikaUi.Label(root, "", 360, 748, 680, 36, 24, GlikaUi.Mint, TextAnchor.MiddleLeft);
            message = GlikaUi.Label(root, "", 1300, 748, 1100, 36, 22, GlikaUi.GoldText);
            for (int i = 0; i < 5; i++)
            {
                int slot = i;
                squadSlots[i] = GlikaUi.Button(root, "", 92 + i * 136, 828, 124, 112, 40, GlikaUi.Line, GlikaUi.Dark, () => Slot(slot));
                squadPictures[i] = GlikaUi.Picture(root, null, 92 + i * 136, 828, 108, 100);
            }
            runeOverlay.gameObject.SetActive(false);
            panel.SetActive(false);
        }

        public void SetVisible(bool visible)
        {
            if (root == null) return;
            root.gameObject.SetActive(visible);
            if (visible) { message.text = ""; Refresh(); }
        }

        private static string Next(string[] values, string current) => values[(Array.IndexOf(values, current) + 1) % values.Length];
        private static string T(string value) => GlikaRussianLocalization.Translate(value);
        private static void Caption(Button button, string value) => button.GetComponentInChildren<Text>(true).text = value;

        private static string RoleName(string classId)
        {
            switch (classId)
            {
                case "Defender": return "Защита";
                case "Healer": return "Поддержка";
                case "Commander": return "Контроль";
                case "Атака":
                case "Защита":
                case "Поддержка":
                case "Контроль": return classId;
                default: return "Атака";
            }
        }

        private static Color RarityColor(string rarity)
        {
            switch (rarity)
            {
                case "Legendary": return GlikaUi.Gold;
                case "Epic": return GlikaUi.Violet;
                case "Rare": return GlikaUi.Blue;
                case "Uncommon": return GlikaUi.Green;
                default: return GlikaUi.Grey;
            }
        }


        private void BuildRuneOverlay()
        {
            runeOverlay = GlikaUi.New(root, "Rune Loadout");
            runeOverlay.anchorMin = Vector2.zero; runeOverlay.anchorMax = Vector2.one;
            runeOverlay.offsetMin = Vector2.zero; runeOverlay.offsetMax = Vector2.zero;
            var shade = runeOverlay.gameObject.AddComponent<Image>();
            shade.color = new Color(.004f,.018f,.014f,.99f);
            shade.raycastTarget = true;
            runeHeader = GlikaUi.Label(runeOverlay, "РУНЫ // КУЗНИЦА", 850, 65, 1300, 64, 34, GlikaUi.GoldText);
            runeSummary = GlikaUi.Label(runeOverlay, "", 960, 800, 1680, 105, 18, Color.white, TextAnchor.MiddleLeft);
            runeMessage = GlikaUi.Label(runeOverlay, "Выберите слот, чтобы экипировать руну.", 960, 735, 1600, 48, 20, GlikaUi.GoldText);
            GlikaUi.Button(runeOverlay, "ЗАКРЫТЬ", 1760, 70, 220, 60, 25, GlikaUi.Line, GlikaUi.Dark, CloseRunes);

            float[] centres = { 330f, 960f, 1590f };
            for (int i = 0; i < 6; i++)
            {
                int slot = i;
                int col = i % 3;
                int row = i / 3;
                float x = centres[col];
                float y = row == 0 ? 300f : 585f;
                GlikaUi.Label(runeOverlay, "СЛОТ " + (i + 1), x, y - 70f, 400, 48, 22, GlikaUi.GoldText);
                runeEquipButtons[i] = GlikaUi.Button(runeOverlay, "ЭКИПИРОВАТЬ", x, y, 500, 58, 20,
                    GlikaUi.Line, GlikaUi.Dark, () => EquipNextRune(slot));
                runeBuyButtons[i] = GlikaUi.Button(runeOverlay, "КУПИТЬ", x - 172f, y + 75f, 164, 52, 16,
                    GlikaUi.Blue, GlikaUi.Dark, () => BuyRuneForSlot(slot));
                runeUpgradeButtons[i] = GlikaUi.Button(runeOverlay, "УСИЛИТЬ", x, y + 75f, 164, 52, 16,
                    GlikaUi.Gold, GlikaUi.Dark, () => UpgradeRuneInSlot(slot));
                runeRemoveButtons[i] = GlikaUi.Button(runeOverlay, "СНЯТЬ", x + 172f, y + 75f, 164, 52, 16,
                    GlikaUi.Red, GlikaUi.Dark, () => RemoveRune(slot));
            }
            runeOverlay.gameObject.SetActive(false);
        }

        private void OpenRunes()
        {
            var hero = Best(CollectionRosterService.GetAll(), selectedId);
            if (hero == null)
            {
                message.text = "Сначала выберите своего призванного бойца.";
                return;
            }
            runeOwnerInstanceId = hero.InstanceId;
            runeOverlay.gameObject.SetActive(true);
            runeOverlay.SetAsLastSibling();
            RefreshRuneOverlay();
        }

        private void CloseRunes()
        {
            if (runeOverlay != null) runeOverlay.gameObject.SetActive(false);
            runeOwnerInstanceId = null;
            Refresh();
        }

        private void RefreshRuneOverlay()
        {
            if (runeOverlay == null || string.IsNullOrEmpty(runeOwnerInstanceId)) return;
            var hero = CollectionRosterService.GetAll().FirstOrDefault(x => x.InstanceId == runeOwnerInstanceId);
            if (hero == null)
            {
                runeMessage.text = "Экземпляр бойца не найден.";
                return;
            }

            var equipped = CampaignProgress.GetEquippedRunes(runeOwnerInstanceId);
            var setCounts = new Dictionary<string,int>();
            var inventoryCounts = new int[6];
            for (int slot = 0; slot < 6; slot++)
            {
                var current = equipped[slot];
                float power = current == null ? 1f : CampaignProgress.GetRuneMultiplier(current.Id);
                string caption = current == null ? "ПУСТО" :
                    current.Name + " +" + CampaignProgress.GetRuneLevel(current.Id) + "\n" + RuneCatalog.SetTitle(current.SetId) + "  •  +" +
                    Mathf.RoundToInt(current.Health * power) + " ЗДР / +" + Mathf.RoundToInt(current.Attack * power) +
                    " АТК / +" + Mathf.RoundToInt(current.Defense * power) + " ЗАЩ / +" +
                    Mathf.RoundToInt(current.Speed * power) + " СКР";
                bool maxed = current != null && CampaignProgress.GetRuneLevel(current.Id) >= CampaignProgress.MaxRuneLevel;
                int price = current == null ? 0 : CampaignProgress.GetRuneUpgradeCost(current.Id);
                Caption(runeUpgradeButtons[slot], current == null ? "УСИЛИТЬ" : maxed ? "МАКСИМУМ" : "УСИЛИТЬ " + price);
                runeUpgradeButtons[slot].interactable = current != null && !maxed && CampaignProgress.Current.GoldBalance >= price;
                Caption(runeEquipButtons[slot], caption + "\nНАЖМИТЕ: СМЕНИТЬ");
                runeRemoveButtons[slot].interactable = current != null;

                var options = RuneCatalog.ForSlot(slot);
                int owned = 0;
                foreach (var rune in options) owned += CampaignProgress.GetInventoryQuantity(rune.Id);
                inventoryCounts[slot] = owned;
                Caption(runeBuyButtons[slot], "КУПИТЬ " + options[0].Cost);
                runeBuyButtons[slot].interactable = CampaignProgress.Current.GoldBalance >= options[0].Cost;

                if (current != null)
                {
                    int count;
                    setCounts.TryGetValue(current.SetId, out count);
                    setCounts[current.SetId] = count + 1;
                }
            }

            var parts = new List<string>();
            foreach (var pair in setCounts.OrderBy(x => x.Key))
            {
                float bonus = RuneCatalog.SetBonusPercent(pair.Key, pair.Value) * 100f;
                parts.Add(RuneCatalog.SetTitle(pair.Key) + " " + pair.Value + "/6: " +
                    (bonus > 0 ? "+" + bonus.ToString("0") + "% " + RuneCatalog.StatTitle(pair.Key) : "нужно 2+"));
            }
            runeHeader.text = "РУНЫ // " + SummonService.GetCreatureName(hero.CreatureId) +
                "  •  " + hero.Stars + "★  •  ЗОЛОТО: " + CampaignProgress.Current.GoldBalance;
            runeSummary.text = "КОМПЛЕКТЫ: " + (parts.Count == 0 ? "нет активных" : string.Join("   |   ", parts.ToArray())) +
                "\nРУНЫ В ИНВЕНТАРЕ ПО СЛОТАМ: " + string.Join(" / ", inventoryCounts.Select((n,i) => (i+1) + ":" + n).ToArray()) +
                "\nБонус комплекта: 2 предмета +5%, 4 предмета +10%, 6 предметов +15%.";
        }

        private void EquipNextRune(int slot)
        {
            if (string.IsNullOrEmpty(runeOwnerInstanceId)) return;
            var equipped = CampaignProgress.GetEquippedRunes(runeOwnerInstanceId)[slot];
            var options = RuneCatalog.ForSlot(slot).Where(x =>
                CampaignProgress.GetInventoryQuantity(x.Id) > 0 || (equipped != null && x.Id == equipped.Id)).ToArray();
            if (options.Length == 0)
            {
                runeMessage.text = "В инвентаре нет рун этого слота. Купите руну за золото.";
                return;
            }
            int currentIndex = equipped == null ? -1 : Array.FindIndex(options, x => x.Id == equipped.Id);
            var next = options[(currentIndex + 1) % options.Length];
            if (!CampaignProgress.EquipRune(runeOwnerInstanceId, slot, next.Id))
                runeMessage.text = "Не удалось экипировать руну. Проверьте инвентарь и сохранение.";
            else runeMessage.text = "Экипирована: " + next.Name + " [" + RuneCatalog.SetTitle(next.SetId) + "].";
            RefreshRuneOverlay();
        }

        private void BuyRuneForSlot(int slot)
        {
            var options = RuneCatalog.ForSlot(slot);
            if (options.Length == 0) return;
            int index = runeShopIndices[slot] % options.Length;
            var rune = options[index];
            if (!CampaignProgress.PurchaseRune(rune.Id))
                runeMessage.text = "Не удалось купить " + rune.Name + ". Недостаточно золота или ошибка сохранения.";
            else
            {
                runeShopIndices[slot] = (index + 1) % options.Length;
                runeMessage.text = "Куплена руна: " + rune.Name + ". Теперь нажмите на слот, чтобы экипировать её.";
            }
            RefreshRuneOverlay();
        }

        private void UpgradeRuneInSlot(int slot)
        {
            var rune = CampaignProgress.GetEquippedRunes(runeOwnerInstanceId)[slot];
            if (rune == null) return;
            runeMessage.text = CampaignProgress.UpgradeRune(rune.Id)
                ? "Руна усилена: " + rune.Name + " +" + CampaignProgress.GetRuneLevel(rune.Id) + "."
                : "Не удалось усилить руну. Проверьте золото.";
            RefreshRuneOverlay();
        }

        private void RemoveRune(int slot)
        {
            if (!CampaignProgress.UnequipRune(runeOwnerInstanceId, slot))
                runeMessage.text = "В этом слоте нет экипированной руны.";
            else runeMessage.text = "Руна снята и возвращена в инвентарь.";
            RefreshRuneOverlay();
        }

        private static int RarityOrder(string rarity) => Array.IndexOf(Rarities, rarity);

        private static CollectionCreatureInstance Best(CollectionCreatureInstance[] owned, string id) =>
            owned.Where(x => x.CreatureId == id).OrderByDescending(x => x.Stars).ThenByDescending(x => x.AcquiredUtcTicks).FirstOrDefault();

        public void Refresh()
        {
            if (root == null) return;
            var owned = CollectionRosterService.GetAll();
            var all = SummonService.GetCatalogCreatureIds()
                .Concat(owned.Select(x => x.CreatureId))
                .Where(id => !string.IsNullOrEmpty(id))
                .Distinct(StringComparer.Ordinal)
                .ToArray();
            var mine = new HashSet<string>(owned.Select(x => x.CreatureId));
            countText.text = "Эхо: " + all.Count(mine.Contains) + " из " + all.Length + "   •   Осколки: " + CollectionRosterService.Shards;
            Caption(rarityButton, "РЕДКОСТЬ: " + (rarityFilter == "" ? "ВСЕ" : T(rarityFilter).ToUpper()));
            Caption(classButton, "РОЛЬ: " + (classFilter == "" ? "ВСЕ" : RoleName(classFilter).ToUpper()));
            GlikaUi.Style(ownedButton, ownedOnly ? GlikaUi.Gold : GlikaUi.Line, ownedOnly ? GlikaUi.Bright : GlikaUi.Dark, 26);

            var shown = all.Where(id =>
                    (rarityFilter == "" || SummonService.GetCreatureRarity(id) == rarityFilter) &&
                    (classFilter == "" || RoleName(SummonService.GetCreatureClass(id)) == classFilter) &&
                    (!ownedOnly || mine.Contains(id)))
                .OrderByDescending(id => mine.Contains(id))
                .ThenByDescending(id => RarityOrder(SummonService.GetCreatureRarity(id)))
                .ThenBy(id => SummonService.GetCreatureName(id)).ToList();
            if (!shown.Contains(selectedId)) selectedId = shown.FirstOrDefault();

            foreach (var card in cards) { card.SetActive(false); Destroy(card); }
            cards.Clear();
            foreach (string id in shown) cards.Add(Card(id, mine.Contains(id)).gameObject);
            ShowHero(owned);
            ShowSquad(owned);
            ShowScrolls();
            if (runeOverlay != null && runeOverlay.gameObject.activeSelf) RefreshRuneOverlay();
        }

        private Button Card(string id, bool has)
        {
            bool chosen = id == selectedId;
            var button = GlikaUi.Button(grid, "", 0, 0, 202, 246, 26, chosen ? GlikaUi.Gold : RarityColor(SummonService.GetCreatureRarity(id)),
                chosen ? GlikaUi.Bright : GlikaUi.Glass, () => { selectedId = id; message.text = ""; Refresh(); });
            if (chosen) ((Image)button.targetGraphic).sprite = GlikaUi.Box(GlikaUi.Bright, GlikaUi.Gold, 6);
            string name = SummonService.GetCreatureName(id);
            var picture = GlikaUi.Picture(button.transform, "Creatures/" + name, 0, 0, 0, 0);
            Fix(picture.rectTransform, 100f, 8f, 180f, 180f);
            if (!has) picture.color = new Color(.18f, .18f, .20f, 1f);
            var label = button.transform.Find("Label").GetComponent<Text>();
            label.text = has ? T(name) : "???";
            label.color = has ? Color.white : GlikaUi.Grey;
            label.alignment = TextAnchor.LowerCenter;
            label.rectTransform.offsetMin = new Vector2(0f, 14f);
            label.transform.SetAsLastSibling();
            return button;
        }

        // a child measured from the top left corner of a card
        private static void Fix(RectTransform rect, float centreX, float top, float width, float height)
        {
            rect.anchorMin = rect.anchorMax = new Vector2(0f, 1f);
            rect.pivot = new Vector2(.5f, 1f);
            rect.anchoredPosition = new Vector2(centreX, -top);
            rect.sizeDelta = new Vector2(width, height);
        }

        private int SlotOf(string instanceId)
        {
            var slots = SquadRosterService.GetSlots();
            for (int i = 0; i < slots.Length; i++) if (slots[i] == instanceId) return i;
            return -1;
        }

        private void ShowHero(CollectionCreatureInstance[] owned)
        {
            bool any = !string.IsNullOrEmpty(selectedId);
            var entry = any ? Best(owned, selectedId) : null;
            string name = any ? SummonService.GetCreatureName(selectedId) : "";
            string rarity = any ? SummonService.GetCreatureRarity(selectedId) : "";
            heroPicture.texture = any ? Resources.Load<Texture2D>("Creatures/" + name) : null;
            heroPicture.enabled = heroPicture.texture != null;
            heroPicture.color = entry == null ? new Color(.18f, .18f, .20f, 1f) : Color.white;
            heroName.text = !any ? "Пусто" : entry == null ? "Не открыт" : T(name);
            heroKind.text = any ? T(rarity) + "  •  " + RoleName(SummonService.GetCreatureClass(selectedId)) : "Измените фильтры";
            heroKind.color = any ? RarityColor(rarity) : GlikaUi.Mint;
            heroStats.text = ""; heroSkill.text = "";
            addButton.interactable = entry != null;
            upgradeButton.interactable = entry != null && CollectionRosterService.GetUpgradeCost(entry.InstanceId) > 0;
            Caption(upgradeButton, "УЛУЧШИТЬ");
            Caption(addButton, "В ОТРЯД");
            if (!any) return;
            if (entry == null) { heroStats.text = "Откройте Эхо\nпризывом."; return; }

            CollectionRosterService.MarkViewed(entry.InstanceId);
            float stars = CollectionRosterService.GetStarStatMultiplier(entry.InstanceId);
            if (SummonService.TryGetCreatureStats(selectedId, out int hp, out int attack, out int defense, out int speed, out string element))
                heroStats.text = "Стихия: " + T(element).ToLower() + "\nЗдоровье " + Mathf.RoundToInt(hp * stars) +
                    "\nАтака " + Mathf.RoundToInt(attack * stars) + "\nЗащита " + Mathf.RoundToInt(defense * stars) +
                    "\nСкорость " + speed + "\nЗвёзды " + entry.Stars + " из " + CollectionRosterService.MaxStars;
            if (SummonService.TryGetCreatureSkillData(selectedId, out string skill, out string effect, out float power, out int cooldown,
                    out string target, out int duration, out int secondary, out bool chain, out float ratio))
                heroSkill.text = "Умения: удар; «" + T(skill) + "» (" + T(effect).ToLower() + "); мощный удар";
            else
                heroSkill.text = "Умения: удар; умение; мощный удар";
            if (SlotOf(entry.InstanceId) >= 0) Caption(addButton, "УБРАТЬ");
            int cost = CollectionRosterService.GetUpgradeCost(entry.InstanceId);
            if (cost > 0) Caption(upgradeButton, "УЛУЧШИТЬ • " + cost);
        }

        private void ShowSquad(CollectionCreatureInstance[] owned)
        {
            var members = new CollectionCreatureInstance[5];
            for (int i = 0; i < 5; i++) members[i] = SquadRosterService.GetMember(i);
            bool empty = members.All(x => x == null);
            squadTitle.text = empty ? "Отряд пуст: в бой идут стартовые Эхо" : "Ваш отряд";
            for (int i = 0; i < 5; i++)
            {
                string name = members[i] != null ? SummonService.GetCreatureName(members[i].CreatureId) : empty ? Starters[i] : null;
                squadPictures[i].texture = name == null ? null : Resources.Load<Texture2D>("Creatures/" + name);
                squadPictures[i].enabled = squadPictures[i].texture != null;
                squadPictures[i].color = empty ? new Color(1f, 1f, 1f, .4f) : Color.white;
                Caption(squadSlots[i], squadPictures[i].enabled ? "" : "+");
            }
        }

        private void ShowScrolls()
        {
            string[] names = { "ПРИЗЫВ", "РЕДКИЙ", "ЛЕГЕНДА" };
            string[] ids = { "BASIC_SUMMON_SCROLL", "RARE_SUMMON_SCROLL", "LEGENDARY_SUMMON_SCROLL" };
            for (int i = 0; i < 3; i++)
            {
                int count = CampaignProgress.GetInventoryQuantity(ids[i]);
                Caption(summonButtons[i], names[i] + "\n<size=24>свитков: " + count + "</size>");
                summonButtons[i].interactable = count > 0;
            }
        }

        private void Summon(string scrollId)
        {
            if (!SummonService.TryClaimScrollReward(scrollId, out SummonResult result, out string error))
            {
                message.text = "Призыв не выполнен: " + error;
                Refresh();
                return;
            }
            selectedId = result.CreatureId;
            rarityFilter = ""; classFilter = "";
            message.text = "Новое Эхо: " + T(result.DisplayName);
            Refresh();
            GlikaSummonCinematicOverlay.Play(root, result);
        }

        private void ToggleSquad()
        {
            var entry = Best(CollectionRosterService.GetAll(), selectedId);
            if (entry == null) return;
            int slot = SlotOf(entry.InstanceId);
            if (slot >= 0) SquadRosterService.Remove(slot);
            else if (!SquadRosterService.AssignToFirstEmpty(entry.InstanceId))
                message.text = "Нет свободного места: нажмите на место в отряде.";
            Refresh();
        }

        // tap a place: put the chosen hero there, or free it
        private void Slot(int slot)
        {
            var entry = Best(CollectionRosterService.GetAll(), selectedId);
            var member = SquadRosterService.GetMember(slot);
            if (entry != null && SlotOf(entry.InstanceId) < 0)
            {
                if (!SquadRosterService.Assign(entry.InstanceId, slot)) message.text = "Не удалось поставить Эхо.";
            }
            else if (member != null) SquadRosterService.Remove(slot);
            Refresh();
        }

        private void Upgrade()
        {
            var entry = Best(CollectionRosterService.GetAll(), selectedId);
            if (entry == null) return;
            message.text = CollectionRosterService.TryUpgrade(entry.InstanceId, out string error) ? "Герой улучшен." : error;
            Refresh();
        }
    }
}
