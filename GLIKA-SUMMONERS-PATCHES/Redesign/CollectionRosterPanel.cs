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
        private static readonly string[] Classes = { "", "Defender", "Warrior", "Ranger", "Mage", "Healer", "Assassin", "Summoner", "Commander" };
        private static readonly string[] Starters = { "IGNIS", "SHIP", "BRUM", "FROST", "VOLT" };

        private RectTransform root, grid;
        private Text countText, heroName, heroKind, heroStats, heroSkill, squadTitle, message, equipmentText;
        private RawImage heroPicture;
        private Button rarityButton, classButton, ownedButton, addButton, upgradeButton;
        private Button equipmentNextButton, equipmentActionButton, equipmentRemoveButton;
        private int selectedEquipmentIndex;
        private readonly Button[] summonButtons = new Button[3];
        private readonly Button[] squadSlots = new Button[5];
        private readonly RawImage[] squadPictures = new RawImage[5];
        private readonly List<GameObject> cards = new List<GameObject>();
        private string selectedId, selectedInstanceId, rarityFilter = "", classFilter = "";
        private bool ownedOnly;

        public void Initialize(Transform parent, Action close)
        {
            var panel = new GameObject("GLIKA Heroes");
            panel.transform.SetParent(parent, false);
            root = panel.AddComponent<RectTransform>();   // take the transform only after this: it replaces the old one
            root.anchorMin = Vector2.zero; root.anchorMax = Vector2.one;
            root.offsetMin = Vector2.zero; root.offsetMax = Vector2.zero;

            GlikaUi.Button(root, "‹ НАЗАД", 130, 60, 210, 76, 28, GlikaUi.Green, GlikaUi.Dark, () => close?.Invoke());
            GlikaUi.Label(root, "ПРИЗЫВ И ГЕРОИ", 960, 58, 800, 70, 44, GlikaUi.Mint);
            GlikaUi.Panel(root, 1648, 61, 500, 72, GlikaUi.Glass, GlikaUi.Gold);
            countText = GlikaUi.Label(root, "", 1648, 61, 480, 60, 26, GlikaUi.GoldText);

            rarityButton = GlikaUi.Button(root, "", 170, 155, 290, 70, 26, GlikaUi.Green, GlikaUi.Dark,
                () => { rarityFilter = Next(Rarities, rarityFilter); Refresh(); });
            classButton = GlikaUi.Button(root, "", 480, 155, 290, 70, 26, GlikaUi.Green, GlikaUi.Dark,
                () => { classFilter = Next(Classes, classFilter); Refresh(); });
            ownedButton = GlikaUi.Button(root, "ТОЛЬКО МОИ", 790, 155, 290, 70, 26, GlikaUi.Green, GlikaUi.Dark,
                () => { ownedOnly = !ownedOnly; Refresh(); });

            // hero cards, scrollable
            var view = GlikaUi.New(root, "Heroes");
            GlikaUi.Place(view, 562, 452, 1076, 504);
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
            GlikaUi.Panel(root, 1508, 460, 776, 520, GlikaUi.Glass, GlikaUi.Green);
            heroPicture = GlikaUi.Picture(root, null, 1320, 405, 380, 380);
            heroName = GlikaUi.Label(root, "", 1700, 240, 370, 60, 44, Color.white, TextAnchor.MiddleLeft);
            heroKind = GlikaUi.Label(root, "", 1700, 312, 370, 80, 26, GlikaUi.Mint, TextAnchor.MiddleLeft);
            heroStats = GlikaUi.Label(root, "", 1700, 420, 370, 150, 24, GlikaUi.Mint, TextAnchor.UpperLeft);
            heroSkill = GlikaUi.Label(root, "", 1508, 520, 730, 42, 21, GlikaUi.GoldText);
            equipmentText = GlikaUi.Label(root, "", 1508, 565, 730, 32, 17, GlikaUi.Mint);
            equipmentNextButton = GlikaUi.Button(root, "СЛЕДУЮЩИЙ ПРЕДМЕТ", 1300, 610, 190, 42, 17, GlikaUi.Green, GlikaUi.Dark, NextEquipment);
            equipmentActionButton = GlikaUi.Button(root, "КУПИТЬ / НАДЕТЬ", 1508, 610, 190, 42, 17, GlikaUi.Green, GlikaUi.Dark, BuyOrEquipSelected);
            equipmentRemoveButton = GlikaUi.Button(root, "СНЯТЬ", 1716, 610, 190, 42, 17, GlikaUi.Green, GlikaUi.Dark, UnequipSelected);
            addButton = GlikaUi.Button(root, "В ОТРЯД", 1300, 672, 320, 72, 30, GlikaUi.Green, GlikaUi.Bright, ToggleSquad);
            upgradeButton = GlikaUi.Button(root, "УЛУЧШИТЬ", 1660, 672, 320, 72, 28, GlikaUi.Green, GlikaUi.Dark, Upgrade);

            // squad and summoning
            squadTitle = GlikaUi.Label(root, "", 344, 744, 660, 44, 24, GlikaUi.Mint, TextAnchor.MiddleLeft);
            message = GlikaUi.Label(root, "", 1300, 740, 1200, 44, 24, GlikaUi.GoldText);
            for (int i = 0; i < 5; i++)
            {
                int slot = i;
                squadSlots[i] = GlikaUi.Button(root, "", 82 + i * 128, 820, 116, 108, 44, GlikaUi.Green, GlikaUi.Dark, () => Slot(slot));
                squadPictures[i] = GlikaUi.Picture(root, null, 82 + i * 128, 820, 100, 100);
            }
            string[] scrolls = { "BASIC", "RARE", "LEGENDARY" };
            Color[] lines = { GlikaUi.Green, GlikaUi.Blue, GlikaUi.Gold };
            Color[] fills = { GlikaUi.Bright, new Color32(14, 34, 58, 245), new Color32(60, 45, 8, 245) };
            for (int i = 0; i < 3; i++)
            {
                string id = scrolls[i];
                summonButtons[i] = GlikaUi.Button(root, "", 887 + i * 406, 820, 394, 108, 36, lines[i], fills[i], () => Summon(id));
            }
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

        private static int RarityOrder(string rarity) => Array.IndexOf(Rarities, rarity);

        private static CollectionCreatureInstance Best(CollectionCreatureInstance[] owned, string id) =>
            owned.Where(x => x.CreatureId == id).OrderByDescending(x => x.Stars).ThenByDescending(x => x.AcquiredUtcTicks).FirstOrDefault();

        private static CollectionCreatureInstance Selected(CollectionCreatureInstance[] owned, string id, string instanceId)
        {
            if (string.IsNullOrEmpty(id)) return null;
            if (!string.IsNullOrEmpty(instanceId))
                return owned.FirstOrDefault(x => x.CreatureId == id && x.InstanceId == instanceId);
            return Best(owned, id);
        }

        public void Refresh()
        {
            if (root == null) return;
            var owned = CollectionRosterService.GetAll();
            var all = SummonService.GetCatalogCreatureIds();
            var mine = new HashSet<string>(owned.Select(x => x.CreatureId));
            countText.text = "Героев: " + all.Count(mine.Contains) + " из " + all.Length + "   •   Осколки: " + CollectionRosterService.Shards;
            Caption(rarityButton, "РЕДКОСТЬ: " + (rarityFilter == "" ? "ВСЕ" : T(rarityFilter).ToUpper()));
            Caption(classButton, "КЛАСС: " + (classFilter == "" ? "ВСЕ" : T(classFilter).ToUpper()));
            GlikaUi.Style(ownedButton, GlikaUi.Green, ownedOnly ? GlikaUi.Bright : GlikaUi.Dark, 26);

            var shown = all.Where(id =>
                    (rarityFilter == "" || SummonService.GetCreatureRarity(id) == rarityFilter) &&
                    (classFilter == "" || SummonService.GetCreatureClass(id) == classFilter) &&
                    (!ownedOnly || mine.Contains(id)))
                .OrderByDescending(id => mine.Contains(id))
                .ThenByDescending(id => RarityOrder(SummonService.GetCreatureRarity(id)))
                .ThenBy(id => SummonService.GetCreatureName(id)).ToList();
            if (!shown.Contains(selectedId)) { selectedId = shown.FirstOrDefault(); selectedInstanceId = null; }
            if (!string.IsNullOrEmpty(selectedInstanceId) && !owned.Any(x => x.InstanceId == selectedInstanceId))
                selectedInstanceId = null;
            if (string.IsNullOrEmpty(selectedInstanceId) && !string.IsNullOrEmpty(selectedId))
                selectedInstanceId = Best(owned, selectedId)?.InstanceId;

            foreach (var card in cards) { card.SetActive(false); Destroy(card); }
            cards.Clear();
            foreach (string id in shown)
            {
                var copies = owned.Where(x => x.CreatureId == id)
                    .OrderByDescending(x => x.AcquiredUtcTicks).ThenBy(x => x.InstanceId, StringComparer.Ordinal).ToArray();
                if (copies.Length == 0) cards.Add(Card(id, null).gameObject);
                else foreach (var copy in copies) cards.Add(Card(id, copy).gameObject);
            }
            ShowHero(owned);
            ShowSquad(owned);
            ShowScrolls();
        }

        private Button Card(string id, CollectionCreatureInstance instance)
        {
            bool has = instance != null;
            bool chosen = id == selectedId && has && instance.InstanceId == selectedInstanceId;
            var button = GlikaUi.Button(grid, "", 0, 0, 202, 246, 26, RarityColor(SummonService.GetCreatureRarity(id)),
                chosen ? new Color32(20, 80, 52, 245) : GlikaUi.Glass, () =>
                {
                    selectedId = id;
                    selectedInstanceId = instance == null ? null : instance.InstanceId;
                    message.text = "";
                    Refresh();
                });
            if (chosen) ((Image)button.targetGraphic).sprite = GlikaUi.Box(new Color32(20, 80, 52, 245), Color.white, 6);
            string name = SummonService.GetCreatureName(id);
            var picture = GlikaUi.Picture(button.transform, "Creatures/" + name, 0, 0, 0, 0);
            Fix(picture.rectTransform, 100f, 8f, 180f, 180f);
            if (!has) picture.color = new Color(.10f, .28f, .20f, 1f);
            var label = button.transform.Find("Label").GetComponent<Text>();
            label.text = !has ? "???" : T(name) + "\nКОПИЯ • " + instance.InstanceId.Substring(0, Math.Min(6, instance.InstanceId.Length));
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
            var entry = any ? Selected(owned, selectedId, selectedInstanceId) : null;
            string name = any ? SummonService.GetCreatureName(selectedId) : "";
            string rarity = any ? SummonService.GetCreatureRarity(selectedId) : "";
            heroPicture.texture = any ? Resources.Load<Texture2D>("Creatures/" + name) : null;
            heroPicture.enabled = heroPicture.texture != null;
            heroPicture.color = entry == null ? new Color(.10f, .28f, .20f, 1f) : Color.white;
            heroName.text = !any ? "Пусто" : entry == null ? "Не открыт" : T(name);
            heroKind.text = any ? T(rarity) + "  •  " + T(SummonService.GetCreatureClass(selectedId)) : "Измените фильтры";
            heroKind.color = any ? RarityColor(rarity) : GlikaUi.Mint;
            heroStats.text = ""; heroSkill.text = "";
            addButton.interactable = entry != null;
            upgradeButton.interactable = entry != null && CollectionRosterService.GetUpgradeCost(entry.InstanceId) > 0;
            Caption(upgradeButton, "УЛУЧШИТЬ");
            RefreshEquipment(entry);
            Caption(addButton, "В ОТРЯД");
            if (!any) return;
            if (entry == null) { heroStats.text = "Откройте героя\nпризывом."; RefreshEquipment(null); return; }

            CollectionRosterService.MarkViewed(entry.InstanceId);
            float stars = CollectionRosterService.GetStarStatMultiplier(entry.InstanceId);
            if (SummonService.TryGetCreatureStats(selectedId, out int hp, out int attack, out int defense, out int speed, out string element))
                heroStats.text = "Стихия: " + T(element).ToLower() + "\nЗдоровье " + Mathf.RoundToInt(hp * stars) +
                    "\nАтака " + Mathf.RoundToInt(attack * stars) + "\nЗащита " + Mathf.RoundToInt(defense * stars) +
                    "\nСкорость " + speed + "\nЗвёзды " + entry.Stars + " из " + CollectionRosterService.MaxStars;
            var equippedItem = CampaignProgress.GetEquippedEquipmentForInstance(entry.InstanceId);
            if (equippedItem != null)
                heroStats.text += "\\nЭкипировка: +" + equippedItem.Health + " HP  +" + equippedItem.Attack +
                    " ATK  +" + equippedItem.Defense + " DEF  +" + equippedItem.Speed + " SPD";
            if (SummonService.TryGetCreatureSkillData(selectedId, out string skill, out string effect, out float power, out int cooldown,
                    out string target, out int duration, out int secondary, out bool chain, out float ratio))
                heroSkill.text = "Умение «" + T(skill) + "»: " + T(effect).ToLower() + ", " + T(target);
            if (SlotOf(entry.InstanceId) >= 0) Caption(addButton, "УБРАТЬ");
            int cost = CollectionRosterService.GetUpgradeCost(entry.InstanceId);
            if (cost > 0) Caption(upgradeButton, "УЛУЧШИТЬ • " + cost);
        }

        private void ShowSquad(CollectionCreatureInstance[] owned)
        {
            var members = new CollectionCreatureInstance[5];
            for (int i = 0; i < 5; i++) members[i] = SquadRosterService.GetMember(i);
            bool empty = members.All(x => x == null);
            squadTitle.text = empty ? "Отряд пуст: в бой идут стартовые герои" : "Ваш отряд";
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
            selectedInstanceId = CollectionRosterService.GetAll()
                .Where(x => x.CreatureId == result.CreatureId)
                .OrderByDescending(x => x.AcquiredUtcTicks).Select(x => x.InstanceId).FirstOrDefault();
            rarityFilter = ""; classFilter = "";
            message.text = "Новый герой: " + T(result.DisplayName);
            Refresh();
            GlikaSummonCinematicOverlay.Play(root, result);
        }

        private void RefreshEquipment(CollectionCreatureInstance entry)
        {
            bool selected = entry != null;
            if (equipmentNextButton != null) equipmentNextButton.interactable = selected && EquipmentCatalog.Items.Count > 0;
            if (equipmentActionButton != null) equipmentActionButton.interactable = selected;
            var equipped = selected ? CampaignProgress.GetEquippedEquipmentForInstance(entry.InstanceId) : null;
            if (equipmentRemoveButton != null) equipmentRemoveButton.interactable = equipped != null;
            var item = EquipmentCatalog.Items.Count > 0
                ? EquipmentCatalog.Items[Mathf.Clamp(selectedEquipmentIndex, 0, EquipmentCatalog.Items.Count - 1)] : null;
            if (!selected)
            {
                equipmentText.text = "Экипировка: выберите конкретную копию героя.";
                return;
            }
            equipmentText.text = "Надето: " + (equipped == null ? "нет" : T(equipped.Name)) +
                "  •  Предмет: " + (item == null ? "нет" : T(item.Name)) +
                "  •  В инвентаре: " + (item == null ? 0 : CampaignProgress.GetInventoryQuantity(item.Id)) +
                "  •  Золото: " + CampaignProgress.Current.GoldBalance;
        }

        private void NextEquipment()
        {
            if (EquipmentCatalog.Items.Count == 0) return;
            selectedEquipmentIndex = (selectedEquipmentIndex + 1) % EquipmentCatalog.Items.Count;
            RefreshEquipment(Selected(CollectionRosterService.GetAll(), selectedId, selectedInstanceId));
        }

        private void BuyOrEquipSelected()
        {
            var entry = Selected(CollectionRosterService.GetAll(), selectedId, selectedInstanceId);
            if (entry == null || EquipmentCatalog.Items.Count == 0) return;
            var item = EquipmentCatalog.Items[Mathf.Clamp(selectedEquipmentIndex, 0, EquipmentCatalog.Items.Count - 1)];
            var currentEquipment = CampaignProgress.GetEquippedEquipmentForInstance(entry.InstanceId);
            if (currentEquipment != null && currentEquipment.Id == item.Id)
            {
                message.text = "Этот предмет уже надет на выбранную копию.";
                RefreshEquipment(entry);
                return;
            }
            if (CampaignProgress.IsEquipmentEquippedByAnotherInstance(item.Id, entry.InstanceId))
            {
                message.text = "Этот предмет уже надет на другую копию героя.";
                return;
            }
            if (CampaignProgress.GetInventoryQuantity(item.Id) <= 0 && !CampaignProgress.PurchaseEquipment(item.Id))
            {
                message.text = "Не хватает золота для покупки " + T(item.Name) + ".";
                RefreshEquipment(entry);
                return;
            }
            if (!CampaignProgress.EquipEquipmentForInstance(entry.InstanceId, entry.CreatureId, item.Id))
            {
                message.text = "Не удалось надеть предмет. Проверьте сохранение.";
                RefreshEquipment(entry);
                return;
            }
            message.text = "Экипировка сохранена: " + T(item.Name);
            Refresh();
        }

        private void UnequipSelected()
        {
            var entry = Selected(CollectionRosterService.GetAll(), selectedId, selectedInstanceId);
            if (entry == null) return;
            message.text = CampaignProgress.UnequipEquipmentForInstance(entry.InstanceId)
                ? "Предмет снят и возвращён в инвентарь."
                : "Не удалось снять предмет.";
            Refresh();
        }

        private void ToggleSquad()
        {
            var entry = Selected(CollectionRosterService.GetAll(), selectedId, selectedInstanceId);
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
            var entry = Selected(CollectionRosterService.GetAll(), selectedId, selectedInstanceId);
            var member = SquadRosterService.GetMember(slot);
            if (entry != null && SlotOf(entry.InstanceId) < 0)
            {
                if (!SquadRosterService.Assign(entry.InstanceId, slot)) message.text = "Не удалось поставить героя.";
            }
            else if (member != null) SquadRosterService.Remove(slot);
            Refresh();
        }

        private void Upgrade()
        {
            var entry = Selected(CollectionRosterService.GetAll(), selectedId, selectedInstanceId);
            if (entry == null) return;
            message.text = CollectionRosterService.TryUpgrade(entry.InstanceId, out string error) ? "Герой улучшен." : error;
            Refresh();
        }
    }
}
