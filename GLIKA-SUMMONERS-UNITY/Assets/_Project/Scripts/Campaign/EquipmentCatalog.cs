using System;
using System.Collections.Generic;
using System.Linq;

namespace Glika.Summoners
{
    [Serializable]
    public sealed class EquipmentDefinition
    {
        public string Id, Name, Description;
        public int Cost, Health, Attack, Defense, Speed;
        public EquipmentDefinition(string id, string name, string description, int cost, int health, int attack, int defense, int speed)
        { Id=id; Name=name; Description=description; Cost=cost; Health=health; Attack=attack; Defense=defense; Speed=speed; }
    }

    public static class EquipmentCatalog
    {
        private static readonly EquipmentDefinition[] items =
        {
            new EquipmentDefinition("MATRIX_CORE", "Matrix Core", "Compact energy heart.", 120, 20, 2, 1, 0),
            new EquipmentDefinition("EMERALD_CLOAK", "Emerald Cloak", "Living defensive weave.", 160, 10, 0, 4, 1),
            new EquipmentDefinition("VOLT_TALISMAN", "Volt Talisman", "Charged speed focus.", 190, 0, 2, 1, 4),
            new EquipmentDefinition("TITAN_PLATE", "Titan Plate", "Heavy ancient armour.", 240, 35, 0, 7, -1),
            new EquipmentDefinition("IGNIS_SIGIL", "Ignis Sigil", "Blazing attack amplifier.", 220, 0, 7, 0, 1)
        };
        public static IReadOnlyList<EquipmentDefinition> Items => items;
        public static EquipmentDefinition Get(string id) => Array.Find(items, x => x.Id == id);
    }
}