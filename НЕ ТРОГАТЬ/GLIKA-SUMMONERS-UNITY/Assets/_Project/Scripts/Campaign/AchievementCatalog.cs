using System.Collections.Generic;

namespace Glika.Summoners
{
    public sealed class AchievementDefinition
    {
        public readonly string Id, Title, Description;
        public AchievementDefinition(string id, string title, string description)
        { Id=id; Title=title; Description=description; }
    }

    public static class AchievementCatalog
    {
        private static readonly AchievementDefinition[] achievements =
        {
            new AchievementDefinition("FIRST_SIGNAL", "First Signal", "Complete stage 1."),
            new AchievementDefinition("CINDER_FALL", "Ashes of the Alpha", "Defeat Cinder Alpha."),
            new AchievementDefinition("DEEPWOOD", "Heart of Deepwood", "Defeat the Mossheart Colossus."),
            new AchievementDefinition("SOVEREIGN", "End of the Matrix", "Complete the final campaign stage."),
            new AchievementDefinition("VETERAN", "Battle-Hardened", "Win 10 campaign battles."),
            new AchievementDefinition("ARMED_TEAM", "Fully Equipped", "Equip all five guardians."),
            new AchievementDefinition("ASCENSION", "Guardian Ascension", "Raise any guardian to level 5.")
        };

        public static IReadOnlyList<AchievementDefinition> All => achievements;

        public static bool IsUnlocked(string id)
        {
            var save = CampaignProgress.Current;
            switch (id)
            {
                case "FIRST_SIGNAL": return save.HighestCompletedStage >= 1;
                case "CINDER_FALL": return save.HighestCompletedStage >= 5;
                case "DEEPWOOD": return save.HighestCompletedStage >= 10;
                case "SOVEREIGN": return save.HighestCompletedStage >= CampaignCatalog.StageCount;
                case "VETERAN": return save.TotalVictories >= 10;
                case "ARMED_TEAM": return save.EquippedItems != null && save.EquippedItems.Length >= 5;
                case "ASCENSION":
                    return CampaignProgress.GetCreatureLevel("IGNIS") >= 5 ||
                           CampaignProgress.GetCreatureLevel("SHIP") >= 5 ||
                           CampaignProgress.GetCreatureLevel("BRUM") >= 5 ||
                           CampaignProgress.GetCreatureLevel("FROST") >= 5 ||
                           CampaignProgress.GetCreatureLevel("VOLT") >= 5;
                default: return false;
            }
        }
    }
}
