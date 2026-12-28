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
pictures = sorted(ART.glob("*.jpg"))
if len(pictures) != 6:
    raise SystemExit(f"MenuArt: expected 6 pictures, found {len(pictures)}")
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

        // In the menu the picture covers the empty arena; in battle it sits behind it.
        private void UpdateBackdrop()
        {
            var view = Camera.main;
            if (view == null) return;
            if (backdropCanvas == null)
            {
                var art = Resources.Load<Texture2D>("Menu/backdrop");
                if (art == null) return;
                var holder = new GameObject("Backdrop");
                backdropCanvas = holder.AddComponent<Canvas>();
                backdropCanvas.renderMode = RenderMode.ScreenSpaceCamera;
                backdropCanvas.sortingOrder = -100;
                var picture = new GameObject("Picture", typeof(RectTransform));
                picture.transform.SetParent(holder.transform, false);
                backdropImage = picture.AddComponent<RawImage>();
                backdropImage.texture = art;
                backdropImage.raycastTarget = false;
                var fit = picture.AddComponent<AspectRatioFitter>();
                fit.aspectMode = AspectRatioFitter.AspectMode.EnvelopeParent;
                fit.aspectRatio = 1846f / 852f;
            }
            backdropCanvas.worldCamera = view;
            backdropCanvas.planeDistance = battleStarted ? 80f : 1f;
            float light = battleStarted ? .6f : shopOpen || collectionOpen ? .35f : .75f;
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
BATTLE.write_text(text, encoding="utf-8")
print("Installed menu backdrop and shop pictures.")
