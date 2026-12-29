#!/usr/bin/env python3
"""Gameplay and rendering fixes, applied to the disposable CI copy after the other patch scripts."""
from pathlib import Path

ASSETS = Path("GLIKA-SUMMONERS-UNITY/Assets")


def patch(relative, pairs):
    path = ASSETS / relative
    source = path.read_text(encoding="utf-8")
    for old, new, expected in pairs:
        found = source.count(old)
        assert found == expected, f"{relative}: expected {expected}, found {found}: {old[:70]!r}"
        source = source.replace(old, new)
    path.write_text(source, encoding="utf-8")


# 1. URP was assigned only from delayCall, which does not run before a batchmode build.
patch("Editor/GlikaUrpProjectSetup.cs", [(
    """                return;
            }

            var pipeline = AssetDatabase.LoadAssetAtPath<UniversalRenderPipelineAsset>(PipelinePath);""",
    """                return;
            }

            ApplyPipeline();
        }

        internal static void ApplyPipeline()
        {
            var pipeline = AssetDatabase.LoadAssetAtPath<UniversalRenderPipelineAsset>(PipelinePath);""", 1)])
patch("Editor/GlikaAndroidBuild.cs", [(
    "            PlayerSettings.productName = \"GLIKA: SUMMONERS\";",
    """            GlikaUrpProjectSetup.ApplyPipeline();
            if (UnityEngine.Rendering.GraphicsSettings.defaultRenderPipeline == null)
                throw new BuildFailedException("[GLIKA] URP pipeline is not assigned.");

            PlayerSettings.productName = "GLIKA: SUMMONERS";""", 1)])

# 2. TextMesh created from code has no font, so nameplates and damage numbers were invisible.
# Kept in its own file: the workflow forbids Renderer material access inside BattlePrototype.
(ASSETS / "_Project/Scripts/UI/GlikaWorldText.cs").write_text("""using UnityEngine;

namespace Glika.Summoners
{
    public static class GlikaWorldText
    {
        public static void ApplyFont(TextMesh text)
        {
            var font = Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");
            text.font = font;
            text.GetComponent<MeshRenderer>().sharedMaterial = font.material;
        }
    }
}
""", encoding="utf-8")

# Text must face the same way as the camera, otherwise it is mirrored.
patch("_Project/Scripts/UI/GlikaNameplateBillboard.cs", [(
    "Quaternion.LookRotation(-camera.transform.forward, Vector3.up)", "camera.transform.rotation", 1)])

patch("_Project/Scripts/Battle/BattlePrototype.cs", [
    ("var text=label.AddComponent<TextMesh>();",
     "var text=label.AddComponent<TextMesh>();GlikaWorldText.ApplyFont(text);", 1),
    ("var text = number.AddComponent<TextMesh>();",
     "var text = number.AddComponent<TextMesh>();\n            GlikaWorldText.ApplyFont(text);", 2),
    ("Quaternion.LookRotation(Camera.main.transform.position - number.transform.position)",
     "Camera.main.transform.rotation", 2),

    # 3. NEXT STAGE kept the previous chapter's arena.
    ("""            round = 0; battleOver = false; battleStarted = true; active = null;
            BuildCombatants();""",
     """            round = 0; battleOver = false; battleStarted = true; active = null;
            if (returnAfterBattleButton != null) returnAfterBattleButton.gameObject.SetActive(false);
            BuildArena();
            BuildCamera();
            BuildCombatants();""", 1),

    # 4. DEFEND was cleared by the next round, often before any enemy could attack.
    ("            foreach(var unit in turnQueue)unit.Defending=false;\n", "", 1),
    ("active=turnQueue[0];ClearTargetSelection();",
     "active=turnQueue[0];active.Defending=false;ClearTargetSelection();", 1),

    # 5. No way back to the campaign after a battle.
    ("private Button pauseButton, resumeButton, returnToCampaignButton;",
     "private Button pauseButton, resumeButton, returnToCampaignButton, returnAfterBattleButton;", 1),
    ("            continueButton.gameObject.SetActive(false);\n            MakeButton(safeAreaRoot,\"<\"",
     """            continueButton.gameObject.SetActive(false);
            MakeButton(safeAreaRoot,"RETURN TO CAMPAIGN",new Vector2(.56f,.20f),new Vector2(360,64),ReturnToCampaign,out returnAfterBattleButton);
            returnAfterBattleButton.gameObject.SetActive(false);
            MakeButton(safeAreaRoot,"<\"""", 1),
    ("if (pauseButton != null) pauseButton.gameObject.SetActive(false);\n                SetButtons(false);return;",
     """if (pauseButton != null) pauseButton.gameObject.SetActive(false);
                if (returnAfterBattleButton != null) returnAfterBattleButton.gameObject.SetActive(true);
                SetButtons(false);return;""", 1),
    ("selectedStageNumber = currentStage == null ? CampaignProgress.HighestUnlockedStage : currentStage.StageNumber;",
     """selectedStageNumber = currentStage == null || won ? CampaignProgress.HighestUnlockedStage : currentStage.StageNumber;""", 1),

    ("""            if (pausePanel != null) pausePanel.SetActive(false);
            foreach (var visual in visuals.Values)""",
     """            if (pausePanel != null) pausePanel.SetActive(false);
            bool won = battleOver && !enemies.Any(x => x.Alive);
            foreach (var visual in visuals.Values)""", 1),

    ("            SetButtons(false);\n            ShowStageSelection();",
     "            SetButtons(false);\n            BuildArena();\n            BuildCamera();\n            ShowStageSelection();", 1),

    # Shop and codex buttons stayed hidden after returning from a battle.
    ("            if (startStageButton != null) startStageButton.gameObject.SetActive(true);\n            if (continueButton",
     """            if (startStageButton != null) startStageButton.gameObject.SetActive(true);
            if (shopButton != null) shopButton.gameObject.SetActive(true);
            if (collectionButton != null) collectionButton.gameObject.SetActive(true);
            if (returnAfterBattleButton != null) returnAfterBattleButton.gameObject.SetActive(false);
            if (continueButton""", 1),

    # 6. A fighter killed by burn stayed standing.
    ("UpdateHealthBar(active);WriteLog(active.Name+\" suffers \"",
     """UpdateHealthBar(active);
                if(!active.Alive&&visuals.TryGetValue(active,out var burnt))burnt.transform.localScale=new Vector3(1,.08f,1);
                WriteLog(active.Name+" suffers \"""", 1),

    # 7. Battle log was half English; repeated messages were dropped.
    ("var linesBefore=logText.text.Split('\\n');if(linesBefore.Length>0 && linesBefore[0]==message)return;", "", 1),
    ("""            WriteLog(source.Name+" "+action+" "+target.Name+" for "+hpDamage+" damage"+(absorbed>0?" ("+absorbed+" shield absorbed).":"." )+affinity);""",
     """            string verb = action == "attacks" ? "атакует" : action == "strikes" ? "бьёт" :
                action == "scorches" ? "опаляет" : action == "overloads" ? "перегружает" :
                action == "chains lightning into" ? "поражает молнией" : "применяет умение на";
            WriteLog(source.Name+" "+verb+" "+target.Name+": "+hpDamage+" урона"+(absorbed>0?" (щит поглотил "+absorbed+").":".")+affinity);""", 1),

    # 8. Codex text was cut off at the bottom.
    ("collectionText.rectTransform.sizeDelta=new Vector2(1120,650);",
     """collectionText.rectTransform.sizeDelta=new Vector2(1120,650);
            collectionText.resizeTextForBestFit=true;collectionText.resizeTextMinSize=14;collectionText.resizeTextMaxSize=25;""", 1),

    # Boss names were shown with underscores and never translated.
    ("string displayName = isBoss ? currentStage.BossId : spec.Name;",
     "string displayName = isBoss ? currentStage.BossId.Replace('_', ' ') : spec.Name;", 1),
    ("\"   //   BOSS ENCOUNTER: \" + currentStage.BossId", "\"   //   BOSS ENCOUNTER: \" + currentStage.BossId.Replace('_', ' ')", 1),
])
print("Applied review fixes to the disposable Unity copy.")
