#!/usr/bin/env python3
"""New layout of the menu, battle bar, shop and hero screen (Redesign/*.cs).

Runs at the end of ApplyMenuArt.py, after every patch that edits the old screens.
"""
import shutil
from pathlib import Path

ROOT = Path("GLIKA-SUMMONERS-UNITY/Assets/_Project/Scripts")
SOURCE = Path(__file__).resolve().parent / "Redesign"

shutil.copyfile(SOURCE / "GlikaUi.cs", ROOT / "UI/GlikaUi.cs")
shutil.copyfile(SOURCE / "BattlePrototype.Ui.cs", ROOT / "Battle/BattlePrototype.Ui.cs")
shutil.copyfile(SOURCE / "CollectionRosterPanel.cs", ROOT / "Summoning/CollectionRosterPanel.cs")

path = ROOT / "Battle/BattlePrototype.cs"
text = path.read_text(encoding="utf-8")


def replace(old, new, label):
    global text
    if text.count(old) != 1:
        raise SystemExit(f"UiRedesign: expected exactly one anchor for {label}, found {text.count(old)}")
    text = text.replace(old, new, 1)


replace("public sealed class BattlePrototype : MonoBehaviour", "public sealed partial class BattlePrototype : MonoBehaviour", "class")
replace("BuildArena(); BuildCamera(); BuildHud();", "BuildArena(); BuildCamera(); BuildHud(); LayoutUi();", "layout")
replace("scaler.referenceResolution=new Vector2(1920,1080);go.AddComponent<GraphicRaycaster>();",
        "scaler.referenceResolution=new Vector2(GlikaUi.Width,GlikaUi.Height);scaler.screenMatchMode=CanvasScaler.ScreenMatchMode.Expand;go.AddComponent<GraphicRaycaster>();", "responsive canvas")
replace("            UpdateBackdrop();\n", "            UpdateBackdrop();\n            UpdateUi();\n", "update")
start = text.find("        private void RefreshShopButtons()")
end = text.find("        private void ChangeSelectedStage(", start)
if start < 0 or end < 0:
    raise SystemExit("UiRedesign: old shop method not found")
text = text[:start] + text[end:]
replace("string guardianId = PlayerRoster[selectedGuardianIndex].Name;\n            if (CampaignProgress.GetInventoryQuantity(item.Id) <= 0)",
        "string guardianId = ShopGuardian();\n            if (CampaignProgress.GetInventoryQuantity(item.Id) <= 0)", "shop hero")
# names, health bars and short battle messages
replace("label.transform.localPosition=new Vector3(0,2.7f,0);", "label.transform.localPosition=new Vector3(0,3.0f,0);", "name height")
if "bar.transform.localPosition=new Vector3(0,-.05f,-.2f);" in text:
    replace("bar.transform.localPosition=new Vector3(0,-.05f,-.2f);", "bar.transform.localPosition=new Vector3(0,2.55f,-.15f);", "health bar")
elif "bar.transform.localPosition=new Vector3(0,-.22f,-.9f);" in text:
    replace("bar.transform.localPosition=new Vector3(0,-.22f,-.9f);", "bar.transform.localPosition=new Vector3(0,2.55f,-.15f);", "health bar")
if "bar.localPosition=new Vector3(-.525f*(1-ratio),-.05f,-.2f);" in text:
    replace("bar.localPosition=new Vector3(-.525f*(1-ratio),-.05f,-.2f);", "bar.localPosition=new Vector3(-.525f*(1-ratio),2.55f,-.15f);", "health bar update")
elif "bar.localPosition=new Vector3(-.525f*(1-ratio),-.22f,-.9f);" in text:
    replace("bar.localPosition=new Vector3(-.525f*(1-ratio),-.22f,-.9f);", "bar.localPosition=new Vector3(-.525f*(1-ratio),2.55f,-.15f);", "health bar update")
replace("return lane % 2 == 0 ? 2.5f : 5.4f;", "return lane % 2 == 0 ? 2.3f : 5.7f;", "lanes")
replace('"  //  ELEMENTAL ADVANTAGE!" : multiplier < 1f ? "  //  RESISTED" : ""', '" (сильный удар)" : multiplier < 1f ? " (слабый удар)" : ""', "affinity")
# effects: the old ones were built from flattened spheres and cubes
start = text.find("        private IEnumerator AnimateImpact(")
end = text.find("        private void ShowStageSelection()", start)
if start < 0 or end < 0:
    raise SystemExit("UiRedesign: old effects not found")
text = text[:start] + text[end:]
replace("Destroy(marker.GetComponent<Collider>());marker.SetActive(false);",
        "Destroy(marker.GetComponent<Collider>());marker.GetComponent<MeshRenderer>().enabled=false;MarkerGlow(marker.transform,ally);marker.SetActive(false);",
        "target marker")
replace("float light = battleStarted ? .82f : shopOpen || collectionOpen ? .35f : .75f;",
        "float light = battleStarted ? .94f : shopOpen || collectionOpen ? .18f : .96f;",
        "brighter Matrix backdrop")
replace("text.fontSize = 44;\n            text.characterSize = .075f;",
        "text.fontSize = 64;\n            text.characterSize = .11f;",
        "recovery number size")
replace("text.fontSize = 48;\n            text.characterSize = .075f;",
        "text.fontSize = 72;\n            text.characterSize = .12f;",
        "damage number size")
replace("text.color = absorbed > 0 ? new Color(1f,.78f,.28f) : new Color(1f,.34f,.28f);",
        "text.color = absorbed > 0 ? new Color(.82f,.82f,.82f) : Color.white;",
        "white damage numbers")
replace("const float duration = .72f;",
        "const float duration = .95f;",
        "damage number life")
shutil.copyfile(SOURCE / "GlikaFx.cs", ROOT / "Battle/GlikaFx.cs")
shutil.copyfile(SOURCE / "BattlePrototype.Fx.cs", ROOT / "Battle/BattlePrototype.Fx.cs")
art = ROOT.parent / "Resources/Fx"
art.mkdir(parents=True, exist_ok=True)
FX_META = """fileFormatVersion: 2
guid: {guid}
TextureImporter:
  internalIDToNameTable: []
  externalObjects: {{}}
  serializedVersion: 13
  mipmaps:
    mipMapMode: 0
    enableMipMap: 0
    sRGBTexture: 1
    linearTexture: 0
    fadeOut: 0
    borderMipMap: 0
    mipMapsPreserveCoverage: 0
    alphaTestReferenceValue: 0.5
    mipMapFadeDistanceStart: 1
    mipMapFadeDistanceEnd: 3
  bumpmap:
    convertToNormalMap: 0
    externalNormalMap: 0
    heightScale: 0.25
    normalMapFilter: 0
    flipGreenChannel: 0
  isReadable: 0
  streamingMipmaps: 0
  streamingMipmapsPriority: 0
  vTOnly: 0
  ignoreMipmapLimit: 0
  grayScaleToAlpha: 0
  generateCubemap: 6
  cubemapConvolution: 0
  seamlessCubemap: 0
  textureFormat: 1
  maxTextureSize: 2048
  textureSettings:
    serializedVersion: 2
    filterMode: 1
    aniso: 1
    mipBias: 0
    wrapU: 0
    wrapV: 0
    wrapW: 0
  nPOTScale: 0
  lightmap: 0
  compressionQuality: 100
  spriteMode: 0
  spriteExtrude: 1
  spriteMeshType: 1
  alignment: 0
  spritePivot: {{x: 0.5, y: 0.5}}
  spritePixelsToUnits: 100
  spriteBorder: {{x: 0, y: 0, z: 0, w: 0}}
  spriteGenerateFallbackPhysicsShape: 1
  alphaUsage: 1
  alphaIsTransparency: 1
  spriteTessellationDetail: -1
  textureType: 0
  textureShape: 1
  singleChannelComponent: 0
  flipbookRows: 1
  flipbookColumns: 1
  maxTextureSizeSet: 0
  compressionQualitySet: 0
  textureFormatSet: 0
  ignorePngGamma: 0
  applyGammaDecoding: 0
  swizzle: 50462976
  cookieLightType: 0
  platformSettings:
  - serializedVersion: 4
    buildTarget: DefaultTexturePlatform
    maxTextureSize: 2048
    resizeAlgorithm: 0
    textureFormat: 4
    textureCompression: 0
    compressionQuality: 100
    crunchedCompression: 0
    allowsAlphaSplitting: 0
    overridden: 0
    ignorePlatformSupport: 0
    androidETC2FallbackOverride: 0
    forceMaximumCompressionQuality_BC6H_BC7: 0
  - serializedVersion: 4
    buildTarget: Android
    maxTextureSize: 2048
    resizeAlgorithm: 0
    textureFormat: 4
    textureCompression: 0
    compressionQuality: 100
    crunchedCompression: 0
    allowsAlphaSplitting: 0
    overridden: 1
    ignorePlatformSupport: 0
    androidETC2FallbackOverride: 0
    forceMaximumCompressionQuality_BC6H_BC7: 0
  spriteSheet:
    serializedVersion: 2
    sprites: []
    outline: []
    customData: 
    physicsShape: []
    bones: []
    spriteID: 
    internalID: 0
    vertices: []
    indices: 
    edges: []
    weights: []
    secondaryTextures: []
    spriteCustomMetadata:
      entries: []
    nameFileIdTable: {{}}
  mipmapLimitGroupName: 
  pSDRemoveMatte: 0
  userData: 
  assetBundleName: 
  assetBundleVariant: 
"""
for picture in sorted((SOURCE.parent / "FxArt").glob("*.png")):
    shutil.copyfile(picture, art / picture.name)
    guid = picture.stem.encode("utf-8").hex().ljust(32, "0")[:32]
    (art / (picture.name + ".meta")).write_text(FX_META.format(guid=guid), encoding="utf-8")
ui_art = ROOT.parent / "Resources/Ui"
ui_art.mkdir(parents=True, exist_ok=True)
for picture in sorted((SOURCE.parent / "UiArt").glob("*.png")):
    shutil.copyfile(picture, ui_art / picture.name)
    guid = ("ui" + picture.stem).encode("utf-8").hex().ljust(32, "0")[:32]
    (ui_art / (picture.name + ".meta")).write_text(FX_META.format(guid=guid), encoding="utf-8")
# hero and enemy names on screen are Russian; the code and picture files keep the original ids
NAMES = """            ["IGNIS"]="Игнис",
            ["SHIP"]="Шип",
            ["BRUM"]="Брум",
            ["FROST"]="Фрост",
            ["VOLT"]="Вольт",
            ["CINDER"]="Пепел",
            ["MOSS"]="Мох",
            ["BASALT"]="Базальт",
            ["GLACIER"]="Ледник",
            ["SPARK"]="Искра",
            ["Alden"]="Алден",
            ["Mira"]="Мира",
            ["Tarin"]="Тарин",
            ["Brann"]="Бранн",
            ["Elowen"]="Эловен",
            ["Rusk"]="Раск",
            ["Ketta"]="Кетта",
            ["Mosskin"]="Моховик",
            ["Dorn"]="Дорн",
            ["Pella"]="Пелла",
            ["Iven"]="Айвен",
            ["Seli"]="Сели",
            ["Nox"]="Нокс",
            ["Vey"]="Вей",
            ["Orrin"]="Оррин",
            ["Serah"]="Серра",
            ["Fenra"]="Фенра",
            ["Korr"]="Корр",
            ["Lysette"]="Лизетта",
            ["Varka"]="Варка",
            ["Toma"]="Тома",
            ["Asha"]="Аша",
            ["Rell"]="Релл",
            ["Maelis"]="Маэлис",
            ["Thornak"]="Торнак",
            ["Zerik"]="Зерик",
            ["Oria"]="Ория",
            ["Vaeloria"]="Вэлория",
            ["Draegor"]="Дрейгор",
            ["Aureth"]="Аурет",
"""
for relative, old, new in (
    ("UI/GlikaRussianLocalization.cs", '            ["CHANGE"]="СМЕНИТЬ",\n', '            ["CHANGE"]="СМЕНИТЬ",\n' + NAMES),
    ("Summoning/GlikaSummonCinematicOverlay.cs", "result.DisplayName.ToUpperInvariant()", "GlikaRussianLocalization.Translate(result.DisplayName).ToUpperInvariant()"),
):
    other = (ROOT / relative).read_text(encoding="utf-8")
    if other.count(old) != 1:
        raise SystemExit(f"UiRedesign: names anchor missing in {relative}")
    (ROOT / relative).write_text(other.replace(old, new, 1), encoding="utf-8")
path.write_text(text, encoding="utf-8")
print("Installed the new menu, battle, shop and hero screens.")
