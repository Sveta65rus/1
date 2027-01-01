"""Auto battle and x2 battle speed. Both settings are remembered between launches."""
from pathlib import Path

SCRIPTS = Path("GLIKA-SUMMONERS-UNITY/Assets/_Project/Scripts/Battle")


def patch(name, pairs):
    path = SCRIPTS / name
    text = path.read_text(encoding="utf-8")
    for old, new in pairs:
        if text.count(old) != 1:
            raise SystemExit("Auto battle patch: expected one match in " + name + ": " + old)
        text = text.replace(old, new)
    path.write_text(text, encoding="utf-8")


METHODS = '''private Button autoButton, speedButton;
        private bool autoBattle, doubleSpeed, autoSettingsLoaded;
        private float autoNextAt;
        private Combatant autoSkillFailed;

        private void ToggleAutoBattle()
        {
            autoBattle = !autoBattle;
            autoNextAt = Time.time + .4f;
            PlayerPrefs.SetInt("GLIKA_auto_battle", autoBattle ? 1 : 0);
            PlayerPrefs.Save();
        }

        private void ToggleBattleSpeed()
        {
            doubleSpeed = !doubleSpeed;
            PlayerPrefs.SetInt("GLIKA_battle_speed_x2", doubleSpeed ? 1 : 0);
            PlayerPrefs.Save();
        }

        private void TickAutoBattle()
        {
            if (!autoSettingsLoaded)
            {
                autoSettingsLoaded = true;
                autoBattle = PlayerPrefs.GetInt("GLIKA_auto_battle", 0) == 1;
                doubleSpeed = PlayerPrefs.GetInt("GLIKA_battle_speed_x2", 0) == 1;
            }
            // Pause owns time scale zero; menus always run at normal speed.
            if (!paused) Time.timeScale = battleStarted && !battleOver && doubleSpeed ? 2f : 1f;
            SetToggleCaption(autoButton, autoBattle ? "АВТО ✓" : "АВТО");
            SetToggleCaption(speedButton, doubleSpeed ? "×2" : "×1");

            if (!autoBattle || !battleStarted || battleOver || paused || enemyTurnPending ||
                active == null || !active.IsAlly || Time.time < autoNextAt) return;
            autoNextAt = Time.time + .6f;

            if (selectedTarget == null || !selectedTarget.Alive)
                selectedTarget = enemies.Where(x => x.Alive).OrderBy(x => x.Hp).FirstOrDefault();

            string action = active.UltimateCooldown == 0 ? "ultimate"
                : active.Cooldown == 0 && autoSkillFailed != active ? "skill" : "attack";
            var actor = active;
            int turn = round;
            PlayerAction(action);
            // A skill with nothing to do (a heal at full health) keeps the turn: attack next time.
            autoSkillFailed = action == "skill" && active == actor && round == turn ? actor : null;
        }

        private static void SetToggleCaption(Button button, string caption)
        {
            if (button == null) return;
            var label = button.GetComponentInChildren<Text>(true);
            if (label != null) label.text = caption;
        }

        private void TickAtbGauge()'''

patch("BattlePrototype.cs", [
    ("private void TickAtbGauge()", METHODS),
    ("TickAtbGauge();\n", "TickAtbGauge();\n            TickAutoBattle();\n"),
    ("out ultimateButton);\n",
     "out ultimateButton);\n            MakeButton(safeAreaRoot,\"АВТО\",new Vector2(.66f,.115f),new Vector2(140,88),ToggleAutoBattle,out autoButton);\n            MakeButton(safeAreaRoot,\"×1\",new Vector2(.72f,.115f),new Vector2(140,88),ToggleBattleSpeed,out speedButton);\n"),
    ("if (defendButton != null && defendButton.gameObject.activeSelf != inBattle)",
     "if (autoButton != null && autoButton.gameObject.activeSelf != inBattle)\n                autoButton.gameObject.SetActive(inBattle);\n            if (speedButton != null && speedButton.gameObject.activeSelf != inBattle)\n                speedButton.gameObject.SetActive(inBattle);\n            if (defendButton != null && defendButton.gameObject.activeSelf != inBattle)"),
    ("if (skillButton != null) skillButton.gameObject.SetActive(false);",
     "if (autoButton != null) autoButton.gameObject.SetActive(false);\n            if (speedButton != null) speedButton.gameObject.SetActive(false);\n            if (skillButton != null) skillButton.gameObject.SetActive(false);"),
])

# The two toggles share the free slot between "defend" and "choose target".
patch("BattlePrototype.Ui.cs", [
    ("Dress(targetButton, null, 1536,",
     "Dress(autoButton, null, 1217, 822, 120, 80, 20, GlikaUi.Green, GlikaUi.Dark);\n            Dress(speedButton, null, 1343, 822, 120, 80, 28, GlikaUi.Gold, GlikaUi.Dark);\n            Dress(targetButton, null, 1536,"),
    # The pause button used to cover the turn queue: move it under the turn caption.
    ('Dress(pauseButton, "II", 960, 58,', 'Dress(pauseButton, "II", 1840, 160,'),
])
print("Installed auto battle and x2 speed.")

# Last step of the chain, so every CI job (including the APK build) gets the same elements.
import runpy
runpy.run_path(str(Path(__file__).with_name("ApplyFourElements.py")), run_name="__main__")
