using System;
using UnityEngine;

namespace Glika.Summoners
{
    [Serializable]
    public sealed class CampaignStageDefinition
    {
        public int Chapter;
        public int StageNumber;
        public string Title;
        public string ArenaId;
        public string[] EnemyIds;
        public bool IsBossStage;
        public string BossId;
        public int GoldReward;
        public int ExperienceReward;

        public CampaignStageDefinition(int chapter, int stageNumber, string title, string arenaId,
            string[] enemyIds, bool isBossStage, string bossId, int goldReward, int experienceReward)
        {
            Chapter = chapter; StageNumber = stageNumber; Title = title; ArenaId = arenaId;
            EnemyIds = enemyIds ?? Array.Empty<string>(); IsBossStage = isBossStage;
            BossId = bossId ?? string.Empty; GoldReward = Mathf.Max(0, goldReward);
            ExperienceReward = Mathf.Max(0, experienceReward);
        }
    }
}
