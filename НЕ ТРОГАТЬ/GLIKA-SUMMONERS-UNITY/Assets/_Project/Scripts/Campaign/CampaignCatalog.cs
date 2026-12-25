namespace Glika.Summoners
{
    public static class CampaignCatalog
    {
        public const int StageCount = 15;
        private static readonly CampaignStageDefinition[] stages = BuildStages();
        public static System.Collections.Generic.IReadOnlyList<CampaignStageDefinition> Stages => stages;

        public static CampaignStageDefinition GetStage(int stageNumber)
        {
            return stageNumber < 1 || stageNumber > stages.Length ? null : stages[stageNumber - 1];
        }

        private static CampaignStageDefinition[] BuildStages()
        {
            return new[]
            {
                Stage(1, "First Signal", "emerald_valley", new[] { "CINDER" }, false, "", 60, 40),
                Stage(2, "Overgrown Path", "emerald_valley", new[] { "MOSS", "CINDER" }, false, "", 75, 50),
                Stage(3, "Broken Stones", "emerald_valley", new[] { "BASALT", "MOSS" }, false, "", 90, 60),
                Stage(4, "Cold Front", "emerald_valley", new[] { "GLACIER", "CINDER", "MOSS" }, false, "", 110, 75),
                Stage(5, "Cinder Alpha", "emerald_valley", new[] { "CINDER", "MOSS", "BASALT" }, true, "CINDER_ALPHA", 180, 130),
                Stage(6, "Deepwood Echo", "deepwood", new[] { "MOSS", "MOSS", "SPARK" }, false, "", 130, 90),
                Stage(7, "Stonewake", "deepwood", new[] { "BASALT", "CINDER", "SPARK" }, false, "", 145, 100),
                Stage(8, "Shattered Frost", "deepwood", new[] { "GLACIER", "GLACIER", "MOSS" }, false, "", 160, 115),
                Stage(9, "Storm Crossing", "deepwood", new[] { "SPARK", "CINDER", "BASALT", "MOSS" }, false, "", 180, 130),
                Stage(10, "Mossheart Colossus", "deepwood", new[] { "MOSS", "BASALT", "SPARK" }, true, "MOSSHEART_COLOSSUS", 280, 210),
                Stage(11, "Frozen Ruins", "frozen_ruins", new[] { "GLACIER", "SPARK", "BASALT", "CINDER" }, false, "", 210, 155),
                Stage(12, "Voltage Field", "frozen_ruins", new[] { "SPARK", "SPARK", "GLACIER", "MOSS" }, false, "", 230, 170),
                Stage(13, "Ancient Guardians", "frozen_ruins", new[] { "BASALT", "GLACIER", "CINDER", "SPARK", "MOSS" }, false, "", 255, 190),
                Stage(14, "Last Stand", "frozen_ruins", new[] { "CINDER", "BASALT", "GLACIER", "SPARK", "MOSS" }, false, "", 285, 215),
                Stage(15, "The Matrix Sovereign", "frozen_ruins", new[] { "CINDER", "MOSS", "BASALT", "GLACIER", "SPARK" }, true, "MATRIX_SOVEREIGN", 500, 400)
            };
        }

        private static CampaignStageDefinition Stage(int number, string title, string arena, string[] enemies,
            bool boss, string bossId, int gold, int experience)
        {
            int chapter = number <= 5 ? 1 : number <= 10 ? 2 : 3;
            return new CampaignStageDefinition(chapter, number, title, arena, enemies, boss, bossId, gold, experience);
        }
    }
}
