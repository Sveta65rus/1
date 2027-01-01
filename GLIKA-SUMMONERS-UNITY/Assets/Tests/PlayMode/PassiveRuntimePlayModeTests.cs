using System;
using System.Collections.Generic;
using NUnit.Framework;
using Glika.Summoners;

namespace Glika.Summoners.Tests
{
    public sealed class PassiveRuntimePlayModeTests
    {
        private sealed class Actor
        {
            public bool IsAlly;
            public bool Alive = true;
            public int Hp;
            public int MaxHp;
            public Actor(bool ally, int hp = 100, int maxHp = 100)
            {
                IsAlly = ally;
                Hp = hp;
                MaxHp = maxHp;
            }
        }

        private sealed class RecordingContext : IPassiveExecutionContext
        {
            public readonly List<object> AppliedOwners = new List<object>();
            public bool ApplyResult = true;
            public bool CanTrigger(PassiveDefinition passive, object owner, PassiveEvent passiveEvent)
            {
                return PassiveEventPolicy.IsOwnerRelevant(passive.Trigger, owner, passiveEvent, TeamOf);
            }
            public bool TryApply(PassiveDefinition passive, object owner, PassiveEvent passiveEvent)
            {
                AppliedOwners.Add(owner);
                return ApplyResult;
            }
            public void Log(string message) { }
        }

        private static bool? TeamOf(object value)
        {
            var actor = value as Actor;
            return actor == null ? (bool?)null : actor.IsAlly;
        }

        private static PassiveDefinition CreatePassive(string id = "test.passive", string trigger = "TurnStart",
            float chance = 1f, int cooldown = 0, int limit = 0)
        {
            PassiveDefinition definition;
            string error;
            bool created = PassiveDefinition.TryCreateFromCatalog(id, id, "Test passive", trigger,
                "Damage", "EnemySingle", 1f, 0, cooldown, chance, limit, out definition, out error);
            Assert.That(created, Is.True, error);
            return definition;
        }

        private static PassiveEvent Event(PassiveTrigger trigger, object source = null, object target = null)
        {
            return new PassiveEvent { Trigger = trigger, Source = source, Target = target, Magnitude = 1f };
        }

        [Test]
        public void EventPolicy_CoversAllTenLifecycleTriggers()
        {
            var ally = new Actor(true);
            var allyMate = new Actor(true);
            var enemy = new Actor(false);

            Assert.IsTrue(PassiveEventPolicy.IsOwnerRelevant(PassiveTrigger.BattleStart, ally, Event(PassiveTrigger.BattleStart), TeamOf));
            Assert.IsTrue(PassiveEventPolicy.IsOwnerRelevant(PassiveTrigger.TurnStart, ally, Event(PassiveTrigger.TurnStart, ally), TeamOf));
            Assert.IsTrue(PassiveEventPolicy.IsOwnerRelevant(PassiveTrigger.BeforeAttack, ally, Event(PassiveTrigger.BeforeAttack, ally, enemy), TeamOf));
            Assert.IsTrue(PassiveEventPolicy.IsOwnerRelevant(PassiveTrigger.AfterAttack, ally, Event(PassiveTrigger.AfterAttack, ally, enemy), TeamOf));
            Assert.IsTrue(PassiveEventPolicy.IsOwnerRelevant(PassiveTrigger.BeforeDamage, enemy, Event(PassiveTrigger.BeforeDamage, ally, enemy), TeamOf));
            Assert.IsTrue(PassiveEventPolicy.IsOwnerRelevant(PassiveTrigger.AfterDamage, ally, Event(PassiveTrigger.AfterDamage, ally, enemy), TeamOf));
            Assert.IsTrue(PassiveEventPolicy.IsOwnerRelevant(PassiveTrigger.AfterHeal, allyMate, Event(PassiveTrigger.AfterHeal, ally, allyMate), TeamOf));
            Assert.IsTrue(PassiveEventPolicy.IsOwnerRelevant(PassiveTrigger.AllyDeath, allyMate, Event(PassiveTrigger.AllyDeath, enemy, ally), TeamOf));
            Assert.IsTrue(PassiveEventPolicy.IsOwnerRelevant(PassiveTrigger.EnemyDeath, ally, Event(PassiveTrigger.EnemyDeath, allyMate, enemy), TeamOf));
            Assert.IsTrue(PassiveEventPolicy.IsOwnerRelevant(PassiveTrigger.TurnEnd, ally, Event(PassiveTrigger.TurnEnd, ally), TeamOf));

            Assert.IsFalse(PassiveEventPolicy.IsOwnerRelevant(PassiveTrigger.TurnStart, allyMate, Event(PassiveTrigger.TurnStart, ally), TeamOf));
            Assert.IsFalse(PassiveEventPolicy.IsOwnerRelevant(PassiveTrigger.AllyDeath, enemy, Event(PassiveTrigger.AllyDeath, ally, allyMate), TeamOf));
            Assert.IsFalse(PassiveEventPolicy.IsOwnerRelevant(PassiveTrigger.EnemyDeath, allyMate, Event(PassiveTrigger.EnemyDeath, ally, enemy), TeamOf));
        }

        [Test]
        public void EventBus_DispatchesOnlyToOwnersParticipatingInTheEvent()
        {
            var ally = new Actor(true);
            var allyMate = new Actor(true);
            var passive = CreatePassive();
            var bus = new PassiveEventBus(() => 0.1f);
            var stateA = new PassiveRuntimeState(passive.Id);
            var stateB = new PassiveRuntimeState(passive.Id);
            var context = new RecordingContext();

            bus.Register(ally, passive, stateA);
            bus.Register(allyMate, passive, stateB);
            bus.Register(ally, passive, stateA);

            int count = bus.Publish(Event(PassiveTrigger.TurnStart, ally), context);

            Assert.AreEqual(1, count);
            Assert.AreEqual(1, context.AppliedOwners.Count);
            Assert.AreSame(ally, context.AppliedOwners[0]);
        }

        [Test]
        public void EventBus_KeepsRuntimeStateIndependentForOwnersSharingPassiveId()
        {
            var ownerA = new Actor(true);
            var ownerB = new Actor(false);
            var passive = CreatePassive(trigger: "BattleStart", cooldown: 2);
            var bus = new PassiveEventBus(() => 0.1f);
            var stateA = new PassiveRuntimeState(passive.Id);
            var stateB = new PassiveRuntimeState(passive.Id);
            var context = new RecordingContext();
            bus.Register(ownerA, passive, stateA);
            bus.Register(ownerB, passive, stateB);

            Assert.AreEqual(2, bus.Publish(Event(PassiveTrigger.BattleStart), context));
            Assert.AreEqual(1, stateA.Activations);
            Assert.AreEqual(1, stateB.Activations);
            Assert.AreEqual(2, stateA.CooldownRemaining);
            Assert.AreEqual(2, stateB.CooldownRemaining);

            stateA.TickTurn();
            Assert.AreEqual(1, stateA.CooldownRemaining);
            Assert.AreEqual(2, stateB.CooldownRemaining);
            Assert.AreEqual(1, stateA.Activations);
            Assert.AreEqual(1, stateB.Activations);
        }

        [Test]
        public void EventBus_FailedEffectDoesNotConsumeActivationOrCooldown()
        {
            var owner = new Actor(true);
            var passive = CreatePassive(cooldown: 3);
            var bus = new PassiveEventBus(() => 0.1f);
            var state = new PassiveRuntimeState(passive.Id);
            var context = new RecordingContext { ApplyResult = false };
            bus.Register(owner, passive, state);

            Assert.AreEqual(0, bus.Publish(Event(PassiveTrigger.TurnStart, owner), context));
            Assert.AreEqual(0, state.Activations);
            Assert.AreEqual(0, state.CooldownRemaining);

            context.ApplyResult = true;
            Assert.AreEqual(1, bus.Publish(Event(PassiveTrigger.TurnStart, owner), context));
            Assert.AreEqual(1, state.Activations);
            Assert.AreEqual(3, state.CooldownRemaining);
        }

        [Test]
        public void EventBus_EnforcesInternalCooldownOnOwnerTurns()
        {
            var owner = new Actor(true);
            var passive = CreatePassive(cooldown: 2);
            var bus = new PassiveEventBus(() => 0.1f);
            var state = new PassiveRuntimeState(passive.Id);
            var context = new RecordingContext();
            bus.Register(owner, passive, state);

            Assert.AreEqual(1, bus.Publish(Event(PassiveTrigger.TurnStart, owner), context));
            Assert.AreEqual(0, bus.Publish(Event(PassiveTrigger.TurnStart, owner), context));
            state.TickTurn();
            Assert.AreEqual(0, bus.Publish(Event(PassiveTrigger.TurnStart, owner), context));
            state.TickTurn();
            Assert.AreEqual(1, bus.Publish(Event(PassiveTrigger.TurnStart, owner), context));
        }

        [Test]
        public void EventBus_UsesDeterministicChanceSource()
        {
            var owner = new Actor(true);
            var passive = CreatePassive(chance: 0.25f);
            var context = new RecordingContext();
            var rejected = new PassiveEventBus(() => 0.9f);
            rejected.Register(owner, passive, new PassiveRuntimeState(passive.Id));
            Assert.AreEqual(0, rejected.Publish(Event(PassiveTrigger.TurnStart, owner), context));

            var accepted = new PassiveEventBus(() => 0.1f);
            accepted.Register(owner, passive, new PassiveRuntimeState(passive.Id));
            Assert.AreEqual(1, accepted.Publish(Event(PassiveTrigger.TurnStart, owner), context));

            var zeroChance = new PassiveEventBus(() => 0f);
            var never = CreatePassive(chance: 0f);
            zeroChance.Register(owner, never, new PassiveRuntimeState(never.Id));
            Assert.AreEqual(0, zeroChance.Publish(Event(PassiveTrigger.TurnStart, owner), context));

            var certain = new PassiveEventBus(() => 1f);
            var always = CreatePassive(chance: 1f);
            certain.Register(owner, always, new PassiveRuntimeState(always.Id));
            Assert.AreEqual(1, certain.Publish(Event(PassiveTrigger.TurnStart, owner), context));
        }

        [Test]
        public void EventBus_EnforcesPerBattleActivationLimit()
        {
            var owner = new Actor(true);
            var passive = CreatePassive(limit: 1);
            var bus = new PassiveEventBus(() => 0.1f);
            var context = new RecordingContext();
            bus.Register(owner, passive, new PassiveRuntimeState(passive.Id));

            Assert.AreEqual(1, bus.Publish(Event(PassiveTrigger.TurnStart, owner), context));
            Assert.AreEqual(0, bus.Publish(Event(PassiveTrigger.TurnStart, owner), context));
        }

        [Test]
        public void TargetResolver_UsesValidSelectedTargetsAndSafeFallbacks()
        {
            var caster = new Actor(true, 90, 100);
            var ally = new Actor(true, 40, 100);
            var lowest = new Actor(true, 10, 100);
            var enemy = new Actor(false, 50, 100);
            var deadEnemy = new Actor(false, 0, 100) { Alive = false };

            Func<object, bool> alive = value => ((Actor)value).Alive;
            Func<object, int> hp = value => ((Actor)value).Hp;
            Func<object, int> maxHp = value => ((Actor)value).MaxHp;
            object resolved;

            resolved = PassiveTargetResolver.Resolve(AbilityTargetRule.EnemySingle, caster, enemy,
                new object[] { caster, ally, lowest }, new object[] { enemy, deadEnemy }, alive, hp, maxHp);
            Assert.AreSame(enemy, resolved);
            resolved = PassiveTargetResolver.Resolve(AbilityTargetRule.EnemySingle, caster, deadEnemy,
                new object[] { caster, ally, lowest }, new object[] { deadEnemy, enemy }, alive, hp, maxHp);
            Assert.AreSame(enemy, resolved);
            resolved = PassiveTargetResolver.Resolve(AbilityTargetRule.AllySingle, caster, ally,
                new object[] { caster, ally, lowest }, new object[] { enemy }, alive, hp, maxHp);
            Assert.AreSame(ally, resolved);
            resolved = PassiveTargetResolver.Resolve(AbilityTargetRule.AllyLowestHpRatio, caster, null,
                new object[] { caster, ally, lowest }, new object[] { enemy }, alive, hp, maxHp);
            Assert.AreSame(lowest, resolved);
            resolved = PassiveTargetResolver.Resolve(AbilityTargetRule.Self, caster, enemy,
                new object[] { caster, ally }, new object[] { enemy }, alive, hp, maxHp);
            Assert.AreSame(caster, resolved);
            resolved = PassiveTargetResolver.Resolve(AbilityTargetRule.SelfOrAlly, caster, enemy,
                new object[] { caster, ally }, new object[] { enemy }, alive, hp, maxHp);
            Assert.AreSame(caster, resolved);
            resolved = PassiveTargetResolver.Resolve(AbilityTargetRule.SelfOrAlly, caster, ally,
                new object[] { caster, ally }, new object[] { enemy }, alive, hp, maxHp);
            Assert.AreSame(ally, resolved);
        }

        [Test]
        public void DeathTracker_EmitsEachCombatantDeathOnlyOncePerBattle()
        {
            var dead = new Actor(false, 0, 100) { Alive = false };
            var tracker = new PassiveDeathEventTracker();

            Assert.IsTrue(tracker.TryMark(dead));
            Assert.IsFalse(tracker.TryMark(dead));
            Assert.IsTrue(tracker.Contains(dead));
            tracker.Clear();
            Assert.IsFalse(tracker.Contains(dead));
            Assert.IsTrue(tracker.TryMark(dead));
        }

        [Test]
        public void CatalogFactory_RejectsUnsupportedEffectAndInvalidChance()
        {
            PassiveDefinition definition;
            string error;
            Assert.IsFalse(PassiveDefinition.TryCreateFromCatalog("bad.effect", "Bad", "Test",
                "TurnStart", "DebuffAttack", "EnemySingle", 1f, 1, 0, 1f, 0, out definition, out error));
            Assert.IsFalse(PassiveDefinition.TryCreateFromCatalog("bad.chance", "Bad", "Test",
                "TurnStart", "Damage", "EnemySingle", 1f, 0, 0, 1.1f, 0, out definition, out error));
        }
    }
}
