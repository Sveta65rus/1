using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using UnityEngine.UI;

namespace Glika.Summoners
{
    /// <summary>Runtime collection, fighter-card and five-slot squad interface.</summary>
    public sealed class CollectionRosterPanel : MonoBehaviour
    {
        private Transform root;
        private Action closeAction;
        private Text titleText, detailText, shardsText, filterText, scrollsText, equipmentText;
        private Button basicSummonButton, rareSummonButton, legendarySummonButton;
        private Button equipmentNextButton, equipmentActionButton, equipmentRemoveButton;
        private int selectedEquipmentIndex;
        private RectTransform listContent;
        private ScrollRect scroll;
        private Transform previewRoot;
        private string selectedCreatureId;
        private readonly List<GameObject> rows = new List<GameObject>();
        private readonly Button[] squadButtons = new Button[5];
        private string selectedInstanceId;
        private string rarityFilter = "";
        private string classFilter = "";
        private CollectionSort sort = CollectionSort.AcquiredNewest;
        private bool favoritesOnly, newOnly, duplicatesOnly;
        private static readonly string[] Rarities = { "", "Common", "Uncommon", "Rare", "Epic", "Legendary" };
        private static readonly string[] Classes = { "", "Defender", "Warrior", "Ranger", "Mage", "Healer", "Assassin", "Summoner", "Commander" };
        private static readonly CollectionSort[] Sorts = { CollectionSort.AcquiredNewest, CollectionSort.AcquiredOldest, CollectionSort.Name, CollectionSort.Rarity, CollectionSort.Copies, CollectionSort.Level, CollectionSort.Power };

        public void Initialize(Transform parent, Action close)
        {
            closeAction = close;
            var panel = new GameObject("GLIKA Collection and Squad");
            panel.transform.SetParent(parent, false);
            root = panel.transform;
            var rect = panel.AddComponent<RectTransform>();
            rect.anchorMin = new Vector2(.04f, .07f); rect.anchorMax = new Vector2(.96f, .93f);
            rect.offsetMin = Vector2.zero; rect.offsetMax = Vector2.zero;
            var bg = panel.AddComponent<Image>(); bg.color = new Color(.008f, .035f, .028f, .98f);

            titleText = TextAt(root, "GLIKA // COLLECTION", new Vector2(.03f,.94f), new Vector2(.30f,.08f), 28, TextAnchor.MiddleLeft);
            shardsText = TextAt(root, "SHARDS: 0", new Vector2(.35f,.94f), new Vector2(.13f,.08f), 16, TextAnchor.MiddleRight);
            scrollsText = TextAt(root, "SCROLLS: 0", new Vector2(.51f,.94f), new Vector2(.13f,.08f), 14, TextAnchor.MiddleRight);
            basicSummonButton = ButtonAt(root, "BASIC", new Vector2(.69f,.94f), new Vector2(112,44), SummonBasic);
            rareSummonButton = ButtonAt(root, "RARE", new Vector2(.82f,.94f), new Vector2(112,44), SummonRare);
            legendarySummonButton = ButtonAt(root, "LEGEND", new Vector2(.95f,.94f), new Vector2(112,44), SummonLegendary);
            filterText = TextAt(root, "", new Vector2(.03f,.82f), new Vector2(.94f,.04f), 16, TextAnchor.MiddleLeft);

            ButtonAt(root, "RARITY", new Vector2(.08f,.875f), new Vector2(150,44), CycleRarity);
            ButtonAt(root, "CLASS", new Vector2(.22f,.875f), new Vector2(150,44), CycleClass);
            ButtonAt(root, "SORT", new Vector2(.36f,.875f), new Vector2(150,44), CycleSort);
            ButtonAt(root, "FAVORITES", new Vector2(.50f,.875f), new Vector2(150,44), ToggleFavorites);
            ButtonAt(root, "NEW", new Vector2(.64f,.875f), new Vector2(110,44), ToggleNew);
            ButtonAt(root, "DUPLICATES", new Vector2(.76f,.875f), new Vector2(170,44), ToggleDuplicates);
            ButtonAt(root, "RESET", new Vector2(.91f,.875f), new Vector2(110,44), ResetFilters);

            var scrollGo = new GameObject("Creature List");
            scrollGo.transform.SetParent(root, false);
            var sr = scrollGo.AddComponent<RectTransform>();
            sr.anchorMin = new Vector2(.025f,.20f); sr.anchorMax = new Vector2(.49f,.81f);
            sr.offsetMin = Vector2.zero; sr.offsetMax = Vector2.zero;
            scroll = scrollGo.AddComponent<ScrollRect>();
            var viewport = new GameObject("Viewport");
            viewport.transform.SetParent(scrollGo.transform,false);
            var vr = viewport.AddComponent<RectTransform>(); vr.anchorMin=Vector2.zero; vr.anchorMax=Vector2.one; vr.offsetMin=Vector2.zero; vr.offsetMax=Vector2.zero;
            var vi = viewport.AddComponent<Image>(); vi.color = new Color(.015f,.075f,.052f,.8f);
            viewport.AddComponent<Mask>().showMaskGraphic=false;
            var content = new GameObject("Content");
            content.transform.SetParent(viewport.transform,false);
            listContent = content.AddComponent<RectTransform>();
            listContent.anchorMin = new Vector2(0,1); listContent.anchorMax = new Vector2(1,1);
            listContent.pivot = new Vector2(.5f,1); listContent.anchoredPosition=Vector2.zero;
            listContent.sizeDelta = new Vector2(0,0);
            var layout = content.AddComponent<VerticalLayoutGroup>();
            layout.spacing=8; layout.padding=new RectOffset(8,8,8,8); layout.childControlHeight=true; layout.childControlWidth=true; layout.childForceExpandHeight=false;
            var fitter=content.AddComponent<ContentSizeFitter>(); fitter.verticalFit=ContentSizeFitter.FitMode.PreferredSize;
            scroll.viewport=vr; scroll.content=listContent; scroll.horizontal=false;

            var previewGo = new GameObject("Bestiary Model Preview");
            previewGo.transform.SetParent(root, false);
            var previewRect = previewGo.AddComponent<RectTransform>();
            previewRect.anchorMin = new Vector2(.58f,.62f); previewRect.anchorMax = new Vector2(.96f,.80f);
            previewRect.offsetMin = Vector2.zero; previewRect.offsetMax = Vector2.zero;
            previewRoot = previewGo.transform;
            detailText = TextAt(root, "Выберите героя из бестиария.", new Vector2(.53f,.20f), new Vector2(.43f,.19f), 17, TextAnchor.UpperLeft);
            equipmentText = TextAt(root, "ЭКИПИРОВКА: выберите героя.", new Vector2(.53f,.45f), new Vector2(.43f,.05f), 14, TextAnchor.MiddleLeft);
            equipmentNextButton = ButtonAt(root, "NEXT ITEM", new Vector2(.61f,.55f), new Vector2(140,42), NextEquipment);
            equipmentActionButton = ButtonAt(root, "BUY / EQUIP", new Vector2(.77f,.55f), new Vector2(150,42), BuyOrEquipSelected);
            equipmentRemoveButton = ButtonAt(root, "UNEQUIP", new Vector2(.90f,.55f), new Vector2(110,42), UnequipSelected);
            ButtonAt(root, "ADD TO EMPTY SLOT", new Vector2(.74f,.20f), new Vector2(280,54), AddSelected);
            ButtonAt(root, "DESELECT / CLEAR SLOT", new Vector2(.74f,.32f), new Vector2(300,48), Deselect);
            for(int i=0;i<5;i++)
            {
                int slot=i;
                squadButtons[i]=ButtonAt(root, "SLOT "+(i+1)+": EMPTY", new Vector2(.57f+i*.085f,.10f), new Vector2(140,54), ()=>OnSquadSlot(slot));
            }
            ButtonAt(root, "FAVORITE / UNFAVORITE", new Vector2(.75f,.27f), new Vector2(300,48), ToggleSelectedFavorite);
            ButtonAt(root, "UPGRADE WITH SHARDS", new Vector2(.75f,.39f), new Vector2(300,48), UpgradeSelected);
            ButtonAt(root, "CLOSE", new Vector2(.08f,.10f), new Vector2(180,54), ()=>closeAction?.Invoke());
            CollectionRosterService.GetViewSettings(out rarityFilter, out classFilter, out favoritesOnly, out newOnly, out duplicatesOnly, out sort);
            panel.SetActive(false);
            Refresh();
        }

        public void SetVisible(bool visible)
        {
            if (root == null) return;
            root.gameObject.SetActive(visible);
            if (visible) Refresh();
        }

        public void Refresh()
        {
            if (root == null) return;
            CollectionRosterService.SetViewSettings(rarityFilter,classFilter,favoritesOnly,newOnly,duplicatesOnly,sort);
            shardsText.text = "SHARDS: " + CollectionRosterService.Shards;
            int availableScrolls = CampaignProgress.GetInventoryQuantity("BASIC_SUMMON_SCROLL");
            int rareScrolls = CampaignProgress.GetInventoryQuantity("RARE_SUMMON_SCROLL");
            int legendaryScrolls = CampaignProgress.GetInventoryQuantity("LEGENDARY_SUMMON_SCROLL");
            scrollsText.text = "B " + availableScrolls + "  R " + rareScrolls + "  L " + legendaryScrolls;
            if (basicSummonButton != null) basicSummonButton.interactable = availableScrolls > 0;
            if (rareSummonButton != null) rareSummonButton.interactable = rareScrolls > 0;
            if (legendarySummonButton != null) legendarySummonButton.interactable = legendaryScrolls > 0;
            filterText.text = "RARITY: "+(rarityFilter==""?"ALL":rarityFilter)+"   CLASS: "+(classFilter==""?"ALL":classFilter)+
                "   SORT: "+sort+"   FAVORITES: "+(favoritesOnly?"ON":"OFF")+"   NEW: "+(newOnly?"ON":"OFF")+"   DUPLICATES: "+(duplicatesOnly?"ON":"OFF");
            foreach(var row in rows) Destroy(row);
            rows.Clear();
            var owned = CollectionRosterService.GetAll();
            var catalogIds = SummonService.GetCatalogCreatureIds();
            var cards = new List<string>(catalogIds);
            cards = cards.Where(id =>
                (string.IsNullOrEmpty(rarityFilter) || SummonService.GetCreatureRarity(id) == rarityFilter) &&
                (string.IsNullOrEmpty(classFilter) || SummonService.GetCreatureClass(id) == classFilter))
                .ToList();
            if (favoritesOnly) cards = cards.Where(id => owned.Any(x => x.CreatureId == id && x.IsFavorite)).ToList();
            if (newOnly) cards = cards.Where(id => owned.Any(x => x.CreatureId == id && x.IsNew)).ToList();
            if (duplicatesOnly) cards = cards.Where(id => CollectionRosterService.GetCopyCount(id) > 1).ToList();
            if (sort == CollectionSort.Name) cards = cards.OrderBy(id => SummonService.GetCreatureName(id)).ToList();
            else if (sort == CollectionSort.Rarity) cards = cards.OrderByDescending(id => RarityOrder(SummonService.GetCreatureRarity(id))).ToList();
            else if (sort == CollectionSort.Copies) cards = cards.OrderByDescending(id => CollectionRosterService.GetCopyCount(id)).ToList();
            else cards = cards.OrderBy(id => id).ToList();

            foreach (string creatureId in cards)
            {
                var copies = owned.Where(x => x.CreatureId == creatureId)
                    .OrderByDescending(x => x.AcquiredUtcTicks).ThenBy(x => x.InstanceId, StringComparer.Ordinal).ToArray();
                if (copies.Length == 0)
                {
                    string lockedLabel = "◈ LOCKED  ??? // " + SummonService.GetCreatureRarity(creatureId) + "  //  НЕ ОТКРЫТ";
                    var lockedButton = ButtonAt(listContent, lockedLabel, Vector2.zero, new Vector2(0,64),
                        () => SelectBestiaryEntry(creatureId, null), true);
                    rows.Add(lockedButton.gameObject);
                    continue;
                }

                for (int copyIndex = 0; copyIndex < copies.Length; copyIndex++)
                {
                    var copy = copies[copyIndex];
                    string copyId = copy.InstanceId;
                    string label = "◆ " + SummonService.GetCreatureName(creatureId) +
                        "  //  " + copy.Rarity + "  //  КОПИЯ " + (copyIndex + 1) +
                        "  //  ур. " + copy.Level + "  //  #" + copyId.Substring(0, Math.Min(6, copyId.Length));
                    var button = ButtonAt(listContent, label, Vector2.zero, new Vector2(0,64),
                        () => SelectBestiaryEntry(creatureId, copyId), true);
                    rows.Add(button.gameObject);
                }
            }
            if (cards.Count == 0) detailText.text = "Ничего не найдено. Измените фильтры.";
            RefreshEquipment();
            RefreshSquadSlots();
        }

        private static int RarityOrder(string rarity)
        {
            switch (rarity) { case "Legendary": return 5; case "Epic": return 4; case "Rare": return 3; case "Uncommon": return 2; default: return 1; }
        }

        private void SelectBestiaryEntry(string creatureId, string instanceId)
        {
            selectedCreatureId = creatureId;
            selectedInstanceId = instanceId;
            foreach (Transform child in previewRoot) Destroy(child.gameObject);
            bool unlocked = !string.IsNullOrEmpty(instanceId);
            if (!unlocked)
            {
                string hiddenModelName = SummonService.GetCreatureName(creatureId);
                Color silhouetteAccent = new Color(.08f, .42f, .25f);
                var silhouette = GuardianVisualFactory.Create(hiddenModelName, silhouetteAccent, false, previewRoot);
                foreach (var renderer in silhouette.GetComponentsInChildren<Renderer>(true))
                {
                    var shader = Shader.Find("Universal Render Pipeline/Lit") ?? Shader.Find("Standard");
                    if (shader == null) continue;
                    var dark = new Material(shader);
                    dark.color = new Color(.008f, .018f, .014f, 1f);
                    renderer.material = dark;
                }
                detailText.text = "НЕОТКРЫТЫЙ ГЕРОЙ\n\nСилуэт скрыт до первого призыва.\nРедкость: " +
                    SummonService.GetCreatureRarity(creatureId) + "\nНайдите героя в призыве, чтобы открыть его карточку.";
                RefreshEquipment();
                return;
            }

            var entry = CollectionRosterService.GetAll().FirstOrDefault(x => x.InstanceId == instanceId);
            if (entry == null) { selectedInstanceId = null; Refresh(); return; }
            string modelName = SummonService.GetCreatureName(creatureId);
            GuardianVisualFactory.Create(modelName, new Color(.18f, .78f, .48f), false, previewRoot);
            CollectionRosterService.MarkViewed(instanceId);
            detailText.text = SummonService.GetCreatureCardSummary(creatureId) +
                "\n\nКОПИЙ: " + CollectionRosterService.GetCopyCount(creatureId) +
                "\nЭКЗЕМПЛЯР: " + entry.InstanceId.Substring(0, Math.Min(8, entry.InstanceId.Length)) +
                "\nПОЛУЧЕН: " + new DateTime(entry.AcquiredUtcTicks, DateTimeKind.Utc).ToLocalTime().ToString("g") +
                "\nЗВЁЗДЫ: " + entry.Stars + " / " + CollectionRosterService.MaxStars +
                "\nОСКОЛКИ: " + CollectionRosterService.Shards +
                "\nСЛЕДУЮЩЕЕ УЛУЧШЕНИЕ: " + CollectionRosterService.GetUpgradeCost(instanceId) +
                "\nИЗБРАННОЕ: " + (entry.IsFavorite ? "ДА" : "НЕТ");
            RefreshEquipment();
            RefreshSquadSlots();
        }

        private void Deselect(){selectedInstanceId=null;selectedCreatureId=null;foreach(Transform child in previewRoot)Destroy(child.gameObject);detailText.text="Выбор снят. Нажмите на слот отряда, чтобы освободить его.";RefreshEquipment();}

        private void SummonBasic()
        {
            int available = CampaignProgress.GetInventoryQuantity("BASIC_SUMMON_SCROLL");
            if (available <= 0)
            {
                detailText.text = "НЕТ СВИТКОВ ПРИЗЫВА. Получите BASIC SUMMON SCROLL в наградах кампании.";
                return;
            }

            if (!SummonService.TryClaimBasicSummonReward(out SummonResult result, out string error))
            {
                detailText.text = "ПРИЗЫВ НЕ ВЫПОЛНЕН: " + error;
                Refresh();
                return;
            }

            selectedInstanceId = null;
            detailText.text = "НОВОЕ СУЩЕСТВО!\n" + result.DisplayName +
                "\nРЕДКОСТЬ: " + result.Rarity +
                "\nФРАКЦИЯ: " + result.Faction +
                "\nКЛАСС: " + result.Class +
                "\nСТИХИЯ: " + result.Element +
                "\nОСТАЛОСЬ СВИТКОВ: " + CampaignProgress.GetInventoryQuantity("BASIC_SUMMON_SCROLL");
            Refresh();
        }


        private void SummonRare() { SummonWithScroll("RARE"); }
        private void SummonLegendary() { SummonWithScroll("LEGENDARY"); }

        private void SummonWithScroll(string scrollId)
        {
            int available = CampaignProgress.GetInventoryQuantity(scrollId + "_SUMMON_SCROLL");
            if (available <= 0)
            {
                detailText.text = "НЕТ СВИТКОВ: " + scrollId + ". Получите его в наградах кампании.";
                return;
            }

            if (!SummonService.TryClaimScrollReward(scrollId, out SummonResult result, out string error))
            {
                detailText.text = "ПРИЗЫВ НЕ ВЫПОЛНЕН: " + error;
                Refresh();
                return;
            }

            selectedInstanceId = null;
            detailText.text = "НОВОЕ СУЩЕСТВО!\n" + result.DisplayName +
                "\nРЕДКОСТЬ: " + result.Rarity +
                "\nФРАКЦИЯ: " + result.Faction +
                "\nКЛАСС: " + result.Class +
                "\nСТИХИЯ: " + result.Element +
                "\nОСТАЛОСЬ СВИТКОВ: " + CampaignProgress.GetInventoryQuantity(scrollId + "_SUMMON_SCROLL");
            Refresh();
        }

        private void UpgradeSelected()
        {
            if (string.IsNullOrEmpty(selectedInstanceId))
            {
                detailText.text = "Сначала выберите бойца.";
                return;
            }
            int cost = CollectionRosterService.GetUpgradeCost(selectedInstanceId);
            if (cost <= 0)
            {
                detailText.text = "Боец уже достиг максимальной звёздности или не найден.";
                return;
            }
            if (!CollectionRosterService.TryUpgrade(selectedInstanceId, out string error))
            {
                detailText.text = "УЛУЧШЕНИЕ НЕ ВЫПОЛНЕНО: " + error;
                Refresh();
                return;
            }
            var upgraded = CollectionRosterService.GetAll().FirstOrDefault(x => x.InstanceId == selectedInstanceId);
            detailText.text = "УЛУЧШЕНИЕ СОХРАНЕНО.\nЗВЁЗДЫ: " + upgraded.Stars +
                "\nОСТАЛОСЬ ОСКОЛКОВ: " + CollectionRosterService.Shards +
                "\nСледующая стоимость: " + CollectionRosterService.GetUpgradeCost(selectedInstanceId);
            Refresh();
        }

        private void RefreshEquipment()
        {
            bool selected = !string.IsNullOrEmpty(selectedInstanceId);
            if (equipmentNextButton != null) equipmentNextButton.interactable = selected && EquipmentCatalog.Items.Count > 0;
            if (equipmentActionButton != null) equipmentActionButton.interactable = selected;
            var equipped = selected ? CampaignProgress.GetEquippedEquipmentForInstance(selectedInstanceId) : null;
            if (equipmentRemoveButton != null) equipmentRemoveButton.interactable = equipped != null;
            if (!selected)
            {
                equipmentText.text = "ЭКИПИРОВКА: выберите конкретный экземпляр героя.";
                return;
            }

            var item = EquipmentCatalog.Items.Count > 0
                ? EquipmentCatalog.Items[Mathf.Clamp(selectedEquipmentIndex, 0, EquipmentCatalog.Items.Count - 1)] : null;
            equipmentText.text = "НАДЕТО: " + (equipped == null ? "НЕТ" : equipped.Name) +
                "  |  ВЫБРАНО: " + (item == null ? "НЕТ" : item.Name) +
                "  |  В ИНВЕНТАРЕ: " + (item == null ? 0 : CampaignProgress.GetInventoryQuantity(item.Id)) +
                "  |  ЗОЛОТО: " + CampaignProgress.Current.GoldBalance;
        }

        private void NextEquipment()
        {
            if (string.IsNullOrEmpty(selectedInstanceId) || EquipmentCatalog.Items.Count == 0) return;
            selectedEquipmentIndex = (selectedEquipmentIndex + 1) % EquipmentCatalog.Items.Count;
            RefreshEquipment();
        }

        private void BuyOrEquipSelected()
        {
            if (string.IsNullOrEmpty(selectedInstanceId) || EquipmentCatalog.Items.Count == 0) return;
            var item = EquipmentCatalog.Items[Mathf.Clamp(selectedEquipmentIndex, 0, EquipmentCatalog.Items.Count - 1)];
            if (CampaignProgress.IsEquipmentEquippedByAnotherInstance(item.Id, selectedInstanceId))
            {
                detailText.text = "Этот предмет уже надет на другой экземпляр героя.";
                RefreshEquipment();
                return;
            }

            if (CampaignProgress.GetInventoryQuantity(item.Id) <= 0)
            {
                if (!CampaignProgress.PurchaseEquipment(item.Id))
                {
                    detailText.text = "Не хватает золота для покупки " + item.Name + ".";
                    RefreshEquipment();
                    return;
                }
            }

            if (!CampaignProgress.EquipEquipmentForInstance(selectedInstanceId, selectedCreatureId, item.Id))
            {
                detailText.text = "Не удалось надеть предмет. Проверьте инвентарь и сохранение.";
                RefreshEquipment();
                return;
            }

            detailText.text = "ЭКИПИРОВКА СОХРАНЕНА: " + item.Name +
                "\nHP +" + item.Health + "  ATK +" + item.Attack +
                "  DEF +" + item.Defense + "  SPD +" + item.Speed;
            RefreshEquipment();
        }

        private void UnequipSelected()
        {
            if (string.IsNullOrEmpty(selectedInstanceId)) return;
            if (!CampaignProgress.UnequipEquipmentForInstance(selectedInstanceId))
            {
                detailText.text = "Не удалось снять предмет или экипировка отсутствует.";
                RefreshEquipment();
                return;
            }
            detailText.text = "Предмет снят и возвращён в инвентарь.";
            RefreshEquipment();
        }

        private void ToggleSelectedFavorite()
        {
            if(string.IsNullOrEmpty(selectedInstanceId)) return;
            var entry=CollectionRosterService.GetAll().FirstOrDefault(x=>x.InstanceId==selectedInstanceId);
            if(entry!=null) CollectionRosterService.SetFavorite(selectedInstanceId,!entry.IsFavorite);
            SelectBestiaryEntry(selectedCreatureId, selectedInstanceId);
        }

        private void AddSelected()
        {
            if(string.IsNullOrEmpty(selectedInstanceId)) return;
            if(!SquadRosterService.AssignToFirstEmpty(selectedInstanceId))
                detailText.text="Нет свободного места в отряде или боец уже назначен.";
            RefreshSquadSlots();
        }

        private void OnSquadSlot(int slot)
        {
            string[] slots=SquadRosterService.GetSlots();
            if(!string.IsNullOrEmpty(selectedInstanceId))
            {
                if(!SquadRosterService.Assign(selectedInstanceId,slot))
                    detailText.text="Не удалось назначить экземпляр в этот слот.";
            }
            else if(!string.IsNullOrEmpty(slots[slot])) SquadRosterService.Remove(slot);
            RefreshSquadSlots();
        }

        private void RefreshSquadSlots()
        {
            for(int i=0;i<5;i++)
            {
                var member=SquadRosterService.GetMember(i);
                string caption=member==null ? "SLOT "+(i+1)+": EMPTY" : "SLOT "+(i+1)+": "+SummonService.GetCreatureName(member.CreatureId);
                if(squadButtons[i]!=null)
                {
                    var label=squadButtons[i].GetComponentInChildren<Text>();
                    if(label!=null) label.text=caption;
                }
            }
        }

        private void CycleRarity(){rarityFilter=Rarities[(Array.IndexOf(Rarities,rarityFilter)+1)%Rarities.Length];Refresh();}
        private void CycleClass(){classFilter=Classes[(Array.IndexOf(Classes,classFilter)+1)%Classes.Length];Refresh();}
        private void CycleSort(){sort=Sorts[(Array.IndexOf(Sorts,sort)+1)%Sorts.Length];Refresh();}
        private void ToggleFavorites(){favoritesOnly=!favoritesOnly;Refresh();}
        private void ToggleNew(){newOnly=!newOnly;Refresh();}
        private void ToggleDuplicates(){duplicatesOnly=!duplicatesOnly;Refresh();}
        private void ResetFilters(){rarityFilter="";classFilter="";sort=CollectionSort.AcquiredNewest;favoritesOnly=false;newOnly=false;duplicatesOnly=false;Refresh();}

        private static Text TextAt(Transform parent,string value,Vector2 anchor,Vector2 size,int fontSize,TextAnchor align)
        {
            var go=new GameObject("Text "+value);go.transform.SetParent(parent,false);
            var rect=go.AddComponent<RectTransform>();rect.anchorMin=anchor;rect.anchorMax=anchor+size;rect.offsetMin=Vector2.zero;rect.offsetMax=Vector2.zero;rect.pivot=new Vector2(.5f,.5f);
            var text=go.AddComponent<Text>();text.font=Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");text.text=value;text.fontSize=fontSize;text.alignment=align;text.color=new Color(.65f,1f,.78f);text.horizontalOverflow=HorizontalWrapMode.Wrap;text.verticalOverflow=VerticalWrapMode.Overflow;
            return text;
        }

        private static Button ButtonAt(Transform parent,string caption,Vector2 anchor,Vector2 size,Action action,bool stretch=false)
        {
            var go=new GameObject("Button "+caption);go.transform.SetParent(parent,false);
            var rect=go.AddComponent<RectTransform>();
            if(stretch){rect.anchorMin=new Vector2(0,1);rect.anchorMax=new Vector2(1,1);rect.pivot=new Vector2(.5f,1);rect.sizeDelta=new Vector2(0,size.y);}
            else {rect.anchorMin=anchor;rect.anchorMax=anchor;rect.pivot=new Vector2(.5f,.5f);rect.anchoredPosition=Vector2.zero;rect.sizeDelta=size;}
            var image=go.AddComponent<Image>();image.color=new Color(.025f,.16f,.105f,.98f);
            var button=go.AddComponent<Button>();button.targetGraphic=image;button.onClick.AddListener(()=>action?.Invoke());
            var label=new GameObject("Label");label.transform.SetParent(go.transform,false);
            var lr=label.AddComponent<RectTransform>();lr.anchorMin=Vector2.zero;lr.anchorMax=Vector2.one;lr.offsetMin=Vector2.zero;lr.offsetMax=Vector2.zero;
            var text=label.AddComponent<Text>();text.font=Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");text.text=caption;text.fontSize=17;text.alignment=TextAnchor.MiddleCenter;text.color=new Color(.7f,1f,.8f);
            return button;
        }
    }
}