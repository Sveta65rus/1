#!/usr/bin/env python3
"""Put the owner's creature pictures (Art/*.jpg) into the disposable Unity copy.

Battle: a creature with a picture stands as a framed card facing the camera instead of
the procedural mesh. Bestiary: the picture is shown in the preview and in the list.
Runs after all other patches.
"""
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


pictures = sorted(ART.glob("*.jpg"))
if not pictures:
    raise SystemExit("CreatureArt: no pictures found")
target = ROOT / "Assets/_Project/Resources/Creatures"
target.mkdir(parents=True, exist_ok=True)
for picture in pictures:
    shutil.copyfile(picture, target / picture.name)

# --- battle -----------------------------------------------------------------
factory = FACTORY.read_text(encoding="utf-8")
factory = replace(factory, """            var dark = Color.Lerp(accent""", """            var art = Resources.Load<Texture2D>("Creatures/" + id);
            if (art != null)
            {
                Standee(root.transform, art, accent);
                root.transform.localScale = Vector3.one * (boss ? 1.72f : 1.52f);
                root.AddComponent<GuardianProceduralAnimator>().Initialize(id);
                return root;
            }
            var dark = Color.Lerp(accent""", "standee branch")
factory = replace(factory, "        private static void Limb(", """        private static Mesh cardMesh;

        private static void Standee(Transform root, Texture2D art, Color accent)
        {
            if (cardMesh == null)
            {
                cardMesh = new Mesh { name = "GLIKA_Card" };
                cardMesh.vertices = new[] { new Vector3(-.5f,-.5f,0), new Vector3(-.5f,.5f,0), new Vector3(.5f,.5f,0), new Vector3(.5f,-.5f,0) };
                cardMesh.uv = new[] { new Vector2(0,0), new Vector2(0,1), new Vector2(1,1), new Vector2(1,0) };
                cardMesh.triangles = new[] { 0,1,2, 0,2,3 };
                cardMesh.RecalculateNormals();
                cardMesh.RecalculateBounds();
            }
            var pivot = new GameObject("Art").transform;
            pivot.SetParent(root, false);
            pivot.localPosition = new Vector3(0, .62f, 0);
            pivot.gameObject.AddComponent<GuardianBillboard>();
            Card(pivot, "Frame", null, accent, 1.12f, .01f);
            Card(pivot, "Picture", art, Color.white, 1.04f, 0f);
        }

        private static void Card(Transform parent, string name, Texture2D texture, Color color, float size, float depth)
        {
            var go = new GameObject(name);
            go.transform.SetParent(parent, false);
            go.transform.localPosition = new Vector3(0, 0, depth);
            go.transform.localScale = new Vector3(size, size, 1f);
            go.AddComponent<MeshFilter>().sharedMesh = cardMesh;
            var renderer = go.AddComponent<MeshRenderer>();
            var material = Resources.Load<Material>("GLIKA_RuntimeUnlit");
            if (material == null) { Debug.LogError("[GLIKA] GLIKA_RuntimeUnlit is missing."); renderer.enabled = false; return; }
            renderer.sharedMaterial = material;
            var block = new MaterialPropertyBlock();
            block.SetColor("_BaseColor", color);
            block.SetColor("_Color", color);
            if (texture != null) { block.SetTexture("_BaseMap", texture); block.SetTexture("_MainTex", texture); }
            renderer.SetPropertyBlock(block);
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
                }
                rows.Add(button.gameObject);
""", "list thumbnails")
panel = replace(panel, "        private static int RarityOrder(string rarity)", """        private static readonly Color LockedTint = new Color(.05f, .12f, .09f, 1f);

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
print(f"Installed {len(pictures)} creature pictures: battle cards and bestiary portraits.")
