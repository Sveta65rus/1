using System;
using System.Collections.Generic;
using System.Linq;

namespace Glika.Summoners
{
    /// <summary>Thin, validated squad facade over the persistent collection roster.</summary>
    public static class SquadRosterService
    {
        public const int Capacity = CollectionRosterService.SquadCapacity;

        public static string[] GetSlots() => CollectionRosterService.GetSquad();

        public static bool Assign(string instanceId, int slot)
        {
            if (string.IsNullOrEmpty(instanceId)) return false;
            if (!CollectionRosterService.GetAll().Any(x => x.InstanceId == instanceId)) return false;
            return CollectionRosterService.SetSquadSlot(slot, instanceId);
        }

        public static bool AssignToFirstEmpty(string instanceId)
        {
            var slots = GetSlots();
            for (int i = 0; i < slots.Length; i++)
                if (string.IsNullOrEmpty(slots[i])) return Assign(instanceId, i);
            return false;
        }

        public static bool Remove(int slot) => CollectionRosterService.SetSquadSlot(slot, string.Empty);
        public static bool Swap(int first, int second) => CollectionRosterService.SwapSquadSlots(first, second);
        public static CollectionCreatureInstance GetMember(int slot) => CollectionRosterService.GetSquadCreature(slot);
        public static bool IsValid() => CollectionRosterService.IsSquadValid();

        public static string Validate()
        {
            var slots = GetSlots();
            int filled = slots.Count(x => !string.IsNullOrEmpty(x));
            if (filled == 0) return "Отряд пуст: добавьте хотя бы одного бойца.";
            if (filled > Capacity) return "Превышено количество мест в отряде.";
            if (slots.Where(x => !string.IsNullOrEmpty(x)).Distinct().Count() != filled)
                return "Один экземпляр бойца назначен несколько раз.";
            var ownedIds = new HashSet<string>(CollectionRosterService.GetAll()
                .Where(x => x != null).Select(x => x.InstanceId));
            if (slots.Any(id => !string.IsNullOrEmpty(id) && !ownedIds.Contains(id)))
                return "Слот ссылается на отсутствующего бойца. Пересоберите отряд.";
            return null;
        }
    }
}