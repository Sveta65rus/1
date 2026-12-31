"""Rune upgrades +0..+15 for gold. A level belongs to a rune type, so it covers all its copies."""
from pathlib import Path

path = Path("GLIKA-SUMMONERS-UNITY/Assets/_Project/Scripts/Campaign/CampaignProgress.cs")
text = path.read_text(encoding="utf-8")


def replace(old, new):
    global text
    if text.count(old) != 1:
        raise SystemExit("Rune upgrade patch: expected one match: " + old)
    text = text.replace(old, new)


replace("public sealed class EquippedRuneData {",
        "public sealed class RuneLevelData { public string RuneId; public int Level; }\n\n    [Serializable]\n    public sealed class EquippedRuneData {")
replace("public EquippedRuneData[] EquippedRunes = Array.Empty<EquippedRuneData>();",
        "public EquippedRuneData[] EquippedRunes = Array.Empty<EquippedRuneData>();\n        public RuneLevelData[] RuneLevels = Array.Empty<RuneLevelData>();")
for stat in ("Health", "Attack", "Defense", "Speed"):
    replace("result.%s += rune.%s;" % (stat, stat),
            "result.%s += Mathf.RoundToInt(rune.%s * GetRuneMultiplier(rune.Id));" % (stat, stat))
replace("        public static RuneStatBonuses GetRuneBonuses(", """        public const int MaxRuneLevel = 15;

        public static int GetRuneLevel(string runeId)
        {
            var entry = Array.Find(Current.RuneLevels ?? Array.Empty<RuneLevelData>(), x => x != null && x.RuneId == runeId);
            return entry == null ? 0 : Mathf.Clamp(entry.Level, 0, MaxRuneLevel);
        }

        public static float GetRuneMultiplier(string runeId) => 1f + GetRuneLevel(runeId) * .1f;

        public static int GetRuneUpgradeCost(string runeId) => 100 * (GetRuneLevel(runeId) + 1);

        public static bool UpgradeRune(string runeId)
        {
            var current = Current;
            int level = GetRuneLevel(runeId);
            int cost = GetRuneUpgradeCost(runeId);
            if (RuneCatalog.Get(runeId) == null || level >= MaxRuneLevel || current.GoldBalance < cost) return false;
            var before = current.RuneLevels ?? Array.Empty<RuneLevelData>();
            var list = new System.Collections.Generic.List<RuneLevelData>();
            foreach (var x in before) if (x != null && x.RuneId != runeId) list.Add(x);
            list.Add(new RuneLevelData { RuneId = runeId, Level = level + 1 });
            current.GoldBalance -= cost;
            current.RuneLevels = list.ToArray();
            if (Save()) return true;
            current.GoldBalance += cost;
            current.RuneLevels = before;
            return false;
        }

        public static RuneStatBonuses GetRuneBonuses(""")
path.write_text(text, encoding="utf-8")
print("Installed rune upgrades.")
