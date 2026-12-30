#!/usr/bin/env python3
"""Put the owner's creature pictures (Art/*.png) into the disposable Unity copy.

Battle: a creature with a picture stands as a framed card facing the camera instead of
the procedural mesh. Bestiary: the picture is shown in the preview and in the list.
Runs after all other patches.
"""
import json
import shutil
from pathlib import Path

ROOT = Path("GLIKA-SUMMONERS-UNITY")
ART = Path(__file__).resolve().parent / "Art"
SCRIPTS = ROOT / "Assets/_Project/Scripts"
FACTORY = SCRIPTS / "Battle/GuardianVisualFactory.cs"
BATTLE = SCRIPTS / "Battle/BattlePrototype.cs"
PANEL = SCRIPTS / "Summoning/CollectionRosterPanel.cs"


def replace(text, old, new, label):
    if text.count(old) != 1:
        raise SystemExit(f"CreatureArt: expected exactly one anchor for {label}, found {text.count(old)}")
    return text.replace(old, new, 1)


def between(text, start, end, new, label):
    a = text.find(start)
    b = text.find(end, a)
    if a < 0 or b < 0:
        raise SystemExit(f"CreatureArt: anchor missing for {label}")
    return text[:a] + new + text[b:]


pictures = sorted(ART.glob("*.png"))
if not pictures:
    raise SystemExit("CreatureArt: no pictures found")

# Every catalog creature must resolve to one exact Resources key. Unity's resource
# lookup is case-sensitive on Android/Linux, so do not silently accept case-only matches.
catalog_path = Path(__file__).resolve().parent / "Data/CreatureCatalog.v1.json"
if not catalog_path.is_file():
    raise SystemExit("CreatureArt: creature catalog is missing")
catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
art_keys = [picture.stem for picture in pictures]
folded_keys = [key.casefold() for key in art_keys]
if len(folded_keys) != len(set(folded_keys)):
    raise SystemExit("CreatureArt: duplicate portrait filenames ignoring case")
missing_portraits = sorted(
    creature.get("name", "") for creature in catalog.get("creatures", [])
    if creature.get("name", "") not in art_keys
)
if missing_portraits:
    raise SystemExit("CreatureArt: missing exact-name portraits for catalog creatures: " + ", ".join(missing_portraits))

target = ROOT / "Assets/_Project/Resources/Creatures"
target.mkdir(parents=True, exist_ok=True)
for picture in pictures:
    shutil.copyfile(picture, target / picture.name)

# Verify the copied resource keys, not only the source artwork.
missing_copies = sorted(key + ".png" for key in art_keys if not (target / (key + ".png")).is_file())
if missing_copies:
    raise SystemExit("CreatureArt: portrait copy incomplete: " + ", ".join(missing_copies))

# --- battle -----------------------------------------------------------------
factory = FACTORY.read_text(encoding="utf-8")
factory = replace(factory, """            var dark = Color.Lerp(accent""", """            var art = Resources.Load<Texture2D>("Creatures/" + id);
            if (art != null)
            {
                Standee(root.transform, art, enemy);
                root.transform.localScale = Vector3.one * (boss ? 1.72f : 1.52f);
                root.AddComponent<GuardianProceduralAnimator>().Initialize(id);
                return root;
            }
            var dark = Color.Lerp(accent""", "standee branch")
factory = replace(factory, "        private static void Limb(", """        private static void Standee(Transform root, Texture2D art, bool enemy)
        {
            var go = new GameObject("Art");
            go.transform.SetParent(root, false);
            go.transform.localPosition = new Vector3(0, .62f, 0);
            var renderer = go.AddComponent<SpriteRenderer>();
            // one world unit per 1.35 local units, whatever size the imported texture has
            renderer.sprite = Sprite.Create(art, new Rect(0, 0, art.width, art.height), new Vector2(.5f, .5f), art.width / 1.35f);
            var material = Resources.Load<Material>("GLIKA_Sprite");
            if (material != null) renderer.sharedMaterial = material;
            renderer.flipX = enemy;   // the art looks to the right; enemies must face the player
            renderer.sortingOrder = 10;
            go.AddComponent<GuardianBillboard>();
        }

        private static void Limb(""", "standee methods")
factory = factory.rstrip()
if not factory.endswith("}"):
    raise SystemExit("CreatureArt: unexpected end of factory")
factory = factory[:-1] + """
    /// <summary>Keeps a creature card turned toward the battle camera.</summary>
    public sealed class GuardianBillboard : MonoBehaviour
    {
        private void LateUpdate()
        {
            var view = Camera.main;
            if (view != null) transform.rotation = view.transform.rotation;
        }
    }
}
"""
FACTORY.write_text(factory, encoding="utf-8")

# enemies and bosses get their own pictures instead of borrowing the five guardians'
battle = BATTLE.read_text(encoding="utf-8")
battle = between(battle, "        private string BossVisualId(string bossId)", "        private void BuildCamera()", """        private string BossVisualId(string bossId)
        {
            return bossId;
        }

        private string EnemyVisualId(string name)
        {
            return name;
        }

""", "enemy pictures")
# AnimateIdle remembered the size while the summon animation had it at 2 % and held it there,
# so every creature stayed a dot. GuardianProceduralAnimator owns the scale; idle only bobs.
battle = replace(battle, "                model.localScale = new Vector3(baseScale.x * breathe, baseScale.y * (2f - breathe), baseScale.z * breathe);\n", "", "idle scale")
# zigzag lanes so that the five cards of a team do not cover each other
battle = replace(battle, "allyPad.transform.position=new Vector3(-4.5f,", "allyPad.transform.position=new Vector3(-LaneX(lane),", "ally pad")
battle = replace(battle, "enemyPad.transform.position=new Vector3(4.5f,", "enemyPad.transform.position=new Vector3(LaneX(lane),", "enemy pad")
battle = replace(battle, "root.transform.position=new Vector3(ally?-4.5f:4.5f,", "root.transform.position=new Vector3(ally?-LaneX(lane):LaneX(lane),", "unit position")
battle = replace(battle, "        private void BuildCamera()", """        private static float LaneX(int lane) { return lane % 2 == 0 ? 3.4f : 5.5f; }

        private void BuildCamera()""", "lane helper")
BATTLE.write_text(battle, encoding="utf-8")

# --- cut-out sprites need their shader in the player build --------------------
setup = ROOT / "Assets/Editor/GlikaRuntimeShaderSetup.cs"
text = setup.read_text(encoding="utf-8")
anchor = 'EnsureMaterial("GLIKA_RuntimeUnlit", "Universal Render Pipeline/Unlit", false);'
text = replace(text, anchor, anchor + '\n            EnsureMaterial("GLIKA_Sprite", "Sprites/Default", false);', "sprite material")
setup.write_text(text, encoding="utf-8")

# --- bestiary ---------------------------------------------------------------
panel = PANEL.read_text(encoding="utf-8")
panel = between(panel, "                string hiddenModelName = SummonService.GetCreatureName(creatureId);",
                "                detailText.text = \"НЕОТКРЫТЫЙ ГЕРОЙ",
                "                ShowPortrait(previewRoot, SummonService.GetCreatureName(creatureId), LockedTint);\n", "locked preview")
panel = replace(panel, """            GuardianVisualFactory.Create(modelName, new Color(.18f, .78f, .48f), false, previewRoot);
""", """            ShowPortrait(previewRoot, modelName, Color.white);
""", "unlocked preview")
panel = replace(panel, """                rows.Add(button.gameObject);
""", """                var thumb = ShowPortrait(button.transform, SummonService.GetCreatureName(creatureId), unlocked ? Color.white : LockedTint);
                if (thumb != null)
                {
                    var spot = thumb.rectTransform;
                    spot.anchorMin = spot.anchorMax = new Vector2(0f, .5f);
                    spot.pivot = new Vector2(0f, .5f);
                    spot.anchoredPosition = new Vector2(6f, 0f);
                    spot.sizeDelta = new Vector2(56f, 56f);
                    spot.SetAsFirstSibling();
                    var rowLabel = button.GetComponentInChildren<UnityEngine.UI.Text>();
                    if (rowLabel != null)
                    {
                        var labelRect = rowLabel.rectTransform;
                        labelRect.offsetMin = new Vector2(70f, labelRect.offsetMin.y);
                    }
                }
                rows.Add(button.gameObject);
""", "list thumbnails")
panel = replace(panel, "        private static int RarityOrder(string rarity)", """        private static readonly Color LockedTint = new Color(.16f, .34f, .23f, 1f);

        private static RawImage ShowPortrait(Transform parent, string key, Color tint)
        {
            var art = Resources.Load<Texture2D>("Creatures/" + key);
            if (art == null) return null;
            var go = new GameObject("Portrait", typeof(RectTransform));
            go.transform.SetParent(parent, false);
            var image = go.AddComponent<RawImage>();
            image.texture = art;
            image.color = tint;
            image.raycastTarget = false;
            var rect = image.rectTransform;
            rect.anchorMin = Vector2.zero; rect.anchorMax = Vector2.one;
            rect.offsetMin = Vector2.zero; rect.offsetMax = Vector2.zero;
            var fit = go.AddComponent<AspectRatioFitter>();
            fit.aspectMode = parent.GetComponent<Button>() == null ? AspectRatioFitter.AspectMode.FitInParent : AspectRatioFitter.AspectMode.None;
            fit.aspectRatio = 1f;
            return image;
        }

        private static int RarityOrder(string rarity)""", "portrait helper")
PANEL.write_text(panel, encoding="utf-8")

# Fail CI if either collection surface silently loses its portrait binding.
for required in (
    'ShowPortrait(previewRoot, SummonService.GetCreatureName(creatureId), Color.white);',
    'ShowPortrait(button.transform, SummonService.GetCreatureName(creatureId), unlocked ? Color.white : LockedTint);',
    'Resources.Load<Texture2D>("Creatures/" + key)',
):
    if required not in panel:
        raise SystemExit("CreatureArt: collection portrait binding is missing: " + required)
for required in (
    'Resources.Load<Texture2D>("Creatures/" + id)',
    'Standee(root.transform, art, enemy);',
    'go.AddComponent<GuardianBillboard>();',
):
    if required not in factory:
        raise SystemExit("CreatureArt: battle portrait binding is missing: " + required)

print(f"Installed and validated {len(pictures)} creature pictures: battle standees, bestiary previews and collection thumbnails.")

# summoning access (scroll rewards and buttons)
import runpy
runpy.run_path(str(Path(__file__).resolve().parent / "ApplySummonAccess.py"), run_name="__main__")
runpy.run_path(str(Path(__file__).resolve().parent / "ApplyAbilitySystem.py"), run_name="__main__")
runpy.run_path(str(Path(__file__).resolve().parent / "ApplyBattleAbilityPassiveIntegration.py"), run_name="__main__")
runpy.run_path(str(Path(__file__).resolve().parent / "ApplyMenuArt.py"), run_name="__main__")
