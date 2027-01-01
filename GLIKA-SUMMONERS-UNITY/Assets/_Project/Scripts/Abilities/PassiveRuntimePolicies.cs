using System;
using System.Collections.Generic;
using System.Linq;
using System.Runtime.CompilerServices;

namespace Glika.Summoners
{
    public static class PassiveEventPolicy
    {
        public static bool IsOwnerRelevant(PassiveTrigger trigger, object owner, PassiveEvent passiveEvent,
            Func<object, bool?> isAlly)
        {
            if (owner == null || passiveEvent == null || isAlly == null)
                return false;
            bool? ownerTeam = isAlly(owner);
            if (!ownerTeam.HasValue)
                return false;

            switch (trigger)
            {
                case PassiveTrigger.BattleStart:
                    return true;
                case PassiveTrigger.TurnStart:
                case PassiveTrigger.TurnEnd:
                case PassiveTrigger.BeforeAttack:
                case PassiveTrigger.AfterAttack:
                    return ReferenceEquals(owner, passiveEvent.Source);
                case PassiveTrigger.BeforeDamage:
                case PassiveTrigger.AfterDamage:
                case PassiveTrigger.AfterHeal:
                    return ReferenceEquals(owner, passiveEvent.Source) ||
                           ReferenceEquals(owner, passiveEvent.Target);
                case PassiveTrigger.AllyDeath:
                case PassiveTrigger.EnemyDeath:
                    if (passiveEvent.Target == null)
                        return false;
                    bool? deadTeam = isAlly(passiveEvent.Target);
                    if (!deadTeam.HasValue)
                        return false;
                    return trigger == PassiveTrigger.AllyDeath
                        ? ownerTeam.Value == deadTeam.Value
                        : ownerTeam.Value != deadTeam.Value;
                default:
                    return false;
            }
        }
    }

    public static class PassiveTargetResolver
    {
        public static object Resolve(AbilityTargetRule rule, object caster, object selected,
            IEnumerable<object> allies, IEnumerable<object> enemies,
            Func<object, bool> isAlive, Func<object, int> getHp, Func<object, int> getMaxHp)
        {
            if (caster == null || isAlive == null)
                return null;

            List<object> allyList = (allies ?? Enumerable.Empty<object>())
                .Where(unit => unit != null).ToList();
            List<object> enemyList = (enemies ?? Enumerable.Empty<object>())
                .Where(unit => unit != null).ToList();

            switch (rule)
            {
                case AbilityTargetRule.Self:
                    return caster;
                case AbilityTargetRule.EnemySingle:
                    if (selected != null && isAlive(selected) &&
                        enemyList.Any(unit => ReferenceEquals(unit, selected)))
                        return selected;
                    return enemyList.FirstOrDefault(isAlive);
                case AbilityTargetRule.AllySingle:
                    if (selected != null && isAlive(selected) &&
                        allyList.Any(unit => ReferenceEquals(unit, selected)))
                        return selected;
                    return allyList.FirstOrDefault(isAlive);
                case AbilityTargetRule.AllyLowestHpRatio:
                    if (getHp == null || getMaxHp == null)
                        return null;
                    return allyList.Where(unit => isAlive(unit) && getMaxHp(unit) > 0 &&
                            getHp(unit) < getMaxHp(unit))
                        .OrderBy(unit => (float)getHp(unit) / getMaxHp(unit))
                        .FirstOrDefault();
                case AbilityTargetRule.SelfOrAlly:
                    if (selected != null && isAlive(selected) &&
                        allyList.Any(unit => ReferenceEquals(unit, selected)))
                        return selected;
                    return caster;
                default:
                    return null;
            }
        }
    }

    public sealed class PassiveDeathEventTracker
    {
        private sealed class ReferenceComparer : IEqualityComparer<object>
        {
            public new bool Equals(object left, object right) { return ReferenceEquals(left, right); }
            public int GetHashCode(object value) { return RuntimeHelpers.GetHashCode(value); }
        }

        private readonly HashSet<object> reported = new HashSet<object>(new ReferenceComparer());

        public bool Contains(object unit) { return unit != null && reported.Contains(unit); }
        public bool TryMark(object unit) { return unit != null && reported.Add(unit); }
        public void Clear() { reported.Clear(); }
    }
}
