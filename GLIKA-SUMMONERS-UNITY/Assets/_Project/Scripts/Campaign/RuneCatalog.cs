using System;
using System.Collections.Generic;
using System.Linq;

namespace Glika.Summoners
{
    [Serializable]
    public sealed class RuneDefinition
    {
        public string Id, Name, SetId;
        public int Slot, Cost, Health, Attack, Defense, Speed;
        public RuneDefinition(string id, string name, string setId, int slot, int cost,
            int health, int attack, int defense, int speed)
        { Id=id; Name=name; SetId=setId; Slot=slot; Cost=cost; Health=health; Attack=attack; Defense=defense; Speed=speed; }
    }

    [Serializable]
    public struct RuneStatBonuses
    {
        public int Health, Attack, Defense, Speed;
        public float HealthPercent, AttackPercent, DefensePercent, SpeedPercent;
    }

    public static class RuneCatalog
    {
        private static readonly RuneDefinition[] items =
        {
            // VIGOR: durable health-focused set.
            new RuneDefinition("R_VIGOR_0","Ядро стойкости","VIGOR",0,90,18,0,1,0),
            new RuneDefinition("R_VIGOR_1","Гребень стойкости","VIGOR",1,100,14,0,2,0),
            new RuneDefinition("R_VIGOR_2","Страж стойкости","VIGOR",2,110,16,0,2,0),
            new RuneDefinition("R_VIGOR_3","Печать стойкости","VIGOR",3,120,20,0,1,0),
            new RuneDefinition("R_VIGOR_4","Цепь стойкости","VIGOR",4,130,18,0,2,0),
            new RuneDefinition("R_VIGOR_5","Корона стойкости","VIGOR",5,150,24,0,2,0),
            // FURY: attack-focused set.
            new RuneDefinition("R_FURY_0","Клинок ярости","FURY",0,90,0,3,0,0),
            new RuneDefinition("R_FURY_1","Гребень ярости","FURY",1,100,0,4,0,0),
            new RuneDefinition("R_FURY_2","Страж ярости","FURY",2,110,0,3,1,0),
            new RuneDefinition("R_FURY_3","Печать ярости","FURY",3,120,0,5,0,0),
            new RuneDefinition("R_FURY_4","Цепь ярости","FURY",4,130,0,4,1,0),
            new RuneDefinition("R_FURY_5","Корона ярости","FURY",5,150,0,6,0,0),
            // BASTION: defence-focused set.
            new RuneDefinition("R_BASTION_0","Клинок бастиона","BASTION",0,90,4,0,3,0),
            new RuneDefinition("R_BASTION_1","Гребень бастиона","BASTION",1,100,5,0,4,0),
            new RuneDefinition("R_BASTION_2","Страж бастиона","BASTION",2,110,5,0,4,0),
            new RuneDefinition("R_BASTION_3","Печать бастиона","BASTION",3,120,6,0,5,0),
            new RuneDefinition("R_BASTION_4","Цепь бастиона","BASTION",4,130,6,0,5,0),
            new RuneDefinition("R_BASTION_5","Корона бастиона","BASTION",5,150,8,0,6,0),
            // SWIFT: speed-focused set.
            new RuneDefinition("R_SWIFT_0","Клинок стремительности","SWIFT",0,90,0,1,0,2),
            new RuneDefinition("R_SWIFT_1","Гребень стремительности","SWIFT",1,100,0,1,0,2),
            new RuneDefinition("R_SWIFT_2","Страж стремительности","SWIFT",2,110,0,1,0,3),
            new RuneDefinition("R_SWIFT_3","Печать стремительности","SWIFT",3,120,0,2,0,2),
            new RuneDefinition("R_SWIFT_4","Цепь стремительности","SWIFT",4,130,0,1,1,3),
            new RuneDefinition("R_SWIFT_5","Корона стремительности","SWIFT",5,150,0,2,0,3)
        };

        public static IReadOnlyList<RuneDefinition> Items => items;
        public static RuneDefinition Get(string id) => Array.Find(items, x => x.Id == id);
        public static string SetTitle(string setId)
        {
            switch (setId)
            {
                case "VIGOR": return "СТОЙКОСТЬ";
                case "FURY": return "ЯРОСТЬ";
                case "BASTION": return "БАСТИОН";
                case "SWIFT": return "СТРЕМИТЕЛЬНОСТЬ";
                default: return setId ?? "";
            }
        }
        public static string StatTitle(string setId)
        {
            switch (setId)
            {
                case "VIGOR": return "ЗДР";
                case "FURY": return "АТК";
                case "BASTION": return "ЗАЩ";
                case "SWIFT": return "СКР";
                default: return "";
            }
        }
        public static RuneDefinition[] ForSlot(int slot) => items.Where(x => x.Slot == slot).ToArray();
        public static float SetBonusPercent(string setId, int pieces)
        {
            if (pieces >= 6) return .15f;
            if (pieces >= 4) return .10f;
            if (pieces >= 2) return .05f;
            return 0f;
        }
    }
}
