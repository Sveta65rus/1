#!/usr/bin/env python3
"""Limit summon and collection to the 18 named creatures from the game plan.

Catalog file stays at 30 records so old saves and validators keep working.
Epic/Legendary plan creatures are not named, so those rarities fall back to
the highest rarity that exists among the 18.
"""
from pathlib import Path

SUMMON = Path("GLIKA-SUMMONERS-UNITY/Assets/_Project/Scripts/Summoning/SummonService.cs")
COLLECTION = Path("GLIKA-SUMMONERS-UNITY/Assets/_Project/Scripts/Summoning/CollectionRosterPanel.cs")

HELPER = r'''
        private static readonly string[] TzFirstReleaseNames =
        {
            "Asha", "Seli", "Serah", "Zerik", "Ketta",
            "Lysette", "Orrin", "Pella", "Rusk",
            "Dorn", "Mira", "Mosskin", "Thornak", "Toma",
            "Tarin", "Vey", "Nox", "Fenra"
        };

        private static bool IsTzFirstRelease(SummonCreatureRecord creature)
        {
            if (creature == null || string.IsNullOrEmpty(creature.name)) return false;
            for (int i = 0; i < TzFirstReleaseNames.Length; i++)
                if (string.Equals(creature.name, TzFirstReleaseNames[i], StringComparison.Ordinal))
                    return true;
            return false;
        }

        private static void FillTzReleasePool(List<SummonCreatureRecord> pool, string rarity)
        {
            pool.Clear();
            if (catalog == null || catalog.creatures == null) return;
            foreach (SummonCreatureRecord creature in catalog.creatures)
                if (IsTzFirstRelease(creature) && string.Equals(creature.rarity, rarity, StringComparison.Ordinal))
                    pool.Add(creature);
            if (pool.Count > 0) return;
            string[] fallback = { "Rare", "Uncommon", "Common" };
            foreach (string next in fallback)
            {
                foreach (SummonCreatureRecord creature in catalog.creatures)
                    if (IsTzFirstRelease(creature) && string.Equals(creature.rarity, next, StringComparison.Ordinal))
                        pool.Add(creature);
                if (pool.Count > 0) return;
            }
        }

'''


def replace_once(source: str, old: str, new: str, label: str) -> str:
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"TzFirstRelease: expected exactly one {label}, found {count}")
    return source.replace(old, new, 1)


if not SUMMON.is_file() or not COLLECTION.is_file():
    raise SystemExit("TzFirstRelease: disposable summon/collection sources are missing")

summon = SUMMON.read_text(encoding="utf-8")
if "IsTzFirstRelease(" not in summon:
    summon = replace_once(
        summon,
        "        public static string[] GetCatalogCreatureIds()",
        HELPER + "        public static string[] GetCatalogCreatureIds()",
        "catalog id helper insert",
    )
    summon = replace_once(
        summon,
        """            var pool = new List<SummonCreatureRecord>();
            foreach (SummonCreatureRecord creature in catalog.creatures)
            {
                if (creature != null && string.Equals(creature.rarity, rarity, StringComparison.Ordinal))
                    pool.Add(creature);
            }""",
        """            var pool = new List<SummonCreatureRecord>();
            FillTzReleasePool(pool, rarity);""",
        "summon pool",
    )
    summon = replace_once(
        summon,
        """            var eligible = new List<SummonCreatureRecord>();
            foreach (SummonCreatureRecord creature in catalog.creatures)
                if (creature != null && (creature.rarity == "Rare" ||
                    creature.rarity == "Epic" || creature.rarity == "Legendary"))
                    eligible.Add(creature);""",
        """            var eligible = new List<SummonCreatureRecord>();
            foreach (SummonCreatureRecord creature in catalog.creatures)
                if (IsTzFirstRelease(creature) && (creature.rarity == "Rare" ||
                    creature.rarity == "Epic" || creature.rarity == "Legendary"))
                    eligible.Add(creature);
            if (eligible.Count == 0)
                FillTzReleasePool(eligible, "Rare");""",
        "starter rare pool",
    )
    summon = replace_once(
        summon,
        """            var pool = new List<SummonCreatureRecord>();
            foreach (SummonCreatureRecord creature in catalog.creatures)
                if (creature != null && string.Equals(creature.rarity, rarity, StringComparison.Ordinal))
                    pool.Add(creature);""",
        """            var pool = new List<SummonCreatureRecord>();
            FillTzReleasePool(pool, rarity);""",
        "deterministic summon pool",
    )
    summon = replace_once(
        summon,
        "            return catalog.creatures.Where(x => x != null && !string.IsNullOrEmpty(x.id)).Select(x => x.id).Distinct(StringComparer.Ordinal).ToArray();",
        "            return catalog.creatures.Where(x => IsTzFirstRelease(x) && !string.IsNullOrEmpty(x.id)).Select(x => x.id).Distinct(StringComparer.Ordinal).ToArray();",
        "collection catalog ids",
    )
    SUMMON.write_text(summon, encoding="utf-8")

collection = COLLECTION.read_text(encoding="utf-8")
old_all = "            var all = SummonService.GetCatalogCreatureIds();"
new_all = """            var all = SummonService.GetCatalogCreatureIds()
                .Concat(owned.Select(x => x.CreatureId))
                .Where(id => !string.IsNullOrEmpty(id))
                .Distinct(StringComparer.Ordinal)
                .ToArray();"""
if old_all in collection:
    collection = collection.replace(old_all, new_all, 1)
    if "using System.Linq;" not in collection:
        collection = "using System.Linq;\n" + collection
    COLLECTION.write_text(collection, encoding="utf-8")

summon = SUMMON.read_text(encoding="utf-8")
if "TzRoleName(" in summon and "private static string TzRoleName(" not in summon:
    helper = '''
        private static string TzRoleName(string classId)
        {
            if (classId == "Defender") return "Защита";
            if (classId == "Healer") return "Поддержка";
            if (classId == "Commander") return "Контроль";
            return "Атака";
        }

'''
    needle = "        public static string[] GetCatalogCreatureIds()"
    if needle not in summon:
        raise SystemExit("TzFirstRelease: summon catalog helper is missing")
    SUMMON.write_text(summon.replace(needle, helper + needle, 1), encoding="utf-8")

print("Limited summon and collection to the 18 plan creatures. Extra catalog records stay for old saves.")
