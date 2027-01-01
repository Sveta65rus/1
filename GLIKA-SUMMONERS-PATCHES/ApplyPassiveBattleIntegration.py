#!/usr/bin/env python3
"""Wire catalog passives into the battle lifecycle in the disposable Unity copy."""
from pathlib import Path
import json
import re

ROOT = Path("GLIKA-SUMMONERS-UNITY/Assets/_Project/Scripts")
BATTLE = ROOT / "Battle/BattlePrototype.cs"
PROJECT = Path("GLIKA-SUMMONERS-UNITY")


def replace_once(source, old, new, label):
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"Passive integration: expected one anchor for {label}, found {count}")
    return source.replace(old, new, 1)


def replace_method_once(source, start_marker, end_marker, old, new, label):
    start = source.find(start_marker)
    end = source.find(end_marker, start + len(start_marker)) if start >= 0 else -1
    if start < 0 or end < 0:
        raise SystemExit(f"Passive integration: method boundary missing for {label}")
    method = source[start:end]
    count = method.count(old)
    if count != 1:
        raise SystemExit(f"Passive integration: expected one {label} anchor inside method, found {count}")
    return source[:start] + method.replace(old, new, 1) + source[end:]


if not BATTLE.is_file():
    raise SystemExit("Passive integration: generated BattlePrototype.cs is missing")

battle = BATTLE.read_text(encoding="utf-8")
for directive in ("using System;", "using System.Collections.Generic;", "using System.Linq;"):
    if directive not in battle:
        battle = replace_once(battle, "using UnityEngine;", directive + "\nusing UnityEngine;", "using directives")

fields = """        private readonly PassiveEventBus passiveEventBus = new PassiveEventBus();
        private readonly System.Collections.Generic.Dictionary<Combatant, System.Collections.Generic.List<PassiveRuntimeState>> passiveStatesByOwner =
            new System.Collections.Generic.Dictionary<Combatant, System.Collections.Generic.List<PassiveRuntimeState>>();
        private readonly PassiveDeathEventTracker passiveDeathEventsSent = new PassiveDeathEventTracker();
        private BattlePassiveExecutionContext passiveExecutionContext;
        private bool passiveDispatchInProgress;
        private bool drainingPassiveDeaths;
"""
battle = replace_once(battle, "private string squadBuildError;", "private string squadBuildError;\n" + fields.rstrip(), "passive runtime fields")

battle = replace_method_once(
    battle, "        private void BeginStageCombat()", "        private void RestartStage()",
    "            BuildCombatants();",
    "            BuildCombatants();\n            InitializePassiveRuntime();",
    "initial battle passive registration"
)
battle = replace_method_once(
    battle, "        private void BeginRestartedStage()", "        private void EndTurn()",
    "            BuildCombatants();",
    "            BuildCombatants();\n            InitializePassiveRuntime();",
    "restarted battle passive registration"
)
advance_start = battle.find("        private void AdvanceTurn()")
advance_end = battle.find("        private void EnemyTurn()", advance_start + 1)
if advance_start < 0 or advance_end < 0:
    raise SystemExit("Passive integration: AdvanceTurn method boundaries not found")
advance_method = battle[advance_start:advance_end]
turn_start_pattern = re.compile(
    r"active\s*=\s*turnQueue\s*\[\s*0\s*\]\s*;(?:\s*ClearTargetSelection\s*\(\s*\)\s*;)?"
)
turn_matches = list(turn_start_pattern.finditer(advance_method))
if len(turn_matches) != 1:
    raise SystemExit("Passive integration: expected one ATB active-unit assignment in AdvanceTurn, found " + str(len(turn_matches)) +
                     "; method excerpt: " + repr(advance_method[:1600]))
turn_match = turn_matches[0]
line_start = advance_method.rfind("\n", 0, turn_match.start()) + 1
line_prefix = advance_method[line_start:turn_match.start()]
turn_indent = re.match(r"[ \t]*", line_prefix).group(0)
turn_replacement = (
    turn_indent + "active=turnQueue[0];ClearTargetSelection();\n" +
    turn_indent + "TickPassiveOwner(active);\n" +
    turn_indent + "PublishPassiveEvent(PassiveTrigger.TurnStart, active, active, 1f);\n" +
    turn_indent + "if (!active.Alive) { EndTurn(); return; }"
)
advance_method = advance_method[:turn_match.start()] + turn_replacement + advance_method[turn_match.end():]
battle = battle[:advance_start] + advance_method + battle[advance_end:]

battle = replace_method_once(
    battle, "        private void EndTurn()", "        private void ClearTargetSelection()",
    "            ClearTargetSelection();",
    "            if (active != null) PublishPassiveEvent(PassiveTrigger.TurnEnd, active, active, 1f);\n"
    "            ClearTargetSelection();",
    "TurnEnd lifecycle"
)
battle = replace_method_once(
    battle, "        private void DealDamage(Combatant source", "        private Color ElementColor",
    "        {\n            float multiplier = ElementMultiplier(source.Element, target.Element);",
    """        {
            if (source == null || target == null || !source.Alive || !target.Alive) return;
            PublishPassiveEvent(PassiveTrigger.BeforeAttack, source, target, power);
            if (!source.Alive || !target.Alive) { DispatchPassiveDeathEvents(source); return; }
            PublishPassiveEvent(PassiveTrigger.BeforeDamage, source, target, power);
            if (!source.Alive || !target.Alive) { DispatchPassiveDeathEvents(source); return; }

            int previousHp = target.Hp;
            float multiplier = ElementMultiplier(source.Element, target.Element);""",
    "BeforeAttack and BeforeDamage hooks"
)
battle = replace_method_once(
    battle, "        private void DealDamage(Combatant source", "        private Color ElementColor",
    "            UpdateHealthBar(target);",
    "            UpdateHealthBar(target);\n"
    "            PublishPassiveEvent(PassiveTrigger.AfterDamage, source, target, previousHp - target.Hp);\n"
    "            DispatchPassiveDeathEvents(source);\n"
    "            PublishPassiveEvent(PassiveTrigger.AfterAttack, source, target, previousHp - target.Hp);",
    "AfterDamage and AfterAttack hooks"
)
advance_start = battle.find("        private void AdvanceTurn()")
advance_end = battle.find("        private void EnemyTurn()", advance_start + 1)
if advance_start < 0 or advance_end < 0:
    raise SystemExit("Passive integration: AdvanceTurn method boundaries missing for burn hooks")
advance_method = battle[advance_start:advance_end]
burn_match = re.search(r"if\s*\(\s*active\.BurnTurns\s*>\s*0\s*\)", advance_method)
if burn_match is None:
    raise SystemExit("Passive integration: periodic burn block is missing from AdvanceTurn")
burn_open = advance_method.find("{", burn_match.end())
if burn_open < 0:
    raise SystemExit("Passive integration: periodic burn block has no opening brace")
depth = 0
burn_close = -1
for offset in range(burn_open, len(advance_method)):
    if advance_method[offset] == "{":
        depth += 1
    elif advance_method[offset] == "}":
        depth -= 1
        if depth == 0:
            burn_close = offset
            break
if burn_close < 0:
    raise SystemExit("Passive integration: periodic burn block has no closing brace")
line_start = advance_method.rfind("\n", 0, burn_match.start()) + 1
burn_indent = re.match(r"[ \t]*", advance_method[line_start:burn_match.start()]).group(0)
burn_replacement = """            if (active.BurnTurns > 0 && active.Alive)
            {
                int burnBefore = active.Hp;
                PublishPassiveEvent(PassiveTrigger.BeforeDamage, null, active, active.BurnDamage);
                if (active.Alive)
                {
                    active.Hp = Mathf.Max(0, active.Hp - active.BurnDamage);
                    int burnApplied = burnBefore - active.Hp;
                    active.BurnTurns--;
                    UpdateHealthBar(active);
                    WriteLog(active.Name + " suffers " + active.BurnDamage + " burn damage.");
                    PublishPassiveEvent(PassiveTrigger.AfterDamage, null, active, burnApplied);
                    DispatchPassiveDeathEvents(null);
                }
            }"""
burn_replacement = "\n".join(burn_indent + line if line else "" for line in burn_replacement.split("\n"))
advance_method = advance_method[:line_start] + burn_replacement + advance_method[burn_close + 1:]
battle = battle[:advance_start] + advance_method + battle[advance_end:]

# Publish AfterHeal only after a successful health increase.
battle = replace_method_once(
    battle, "        private bool ApplyAbilityEffect(", "        private bool ApplyCatalogSignatureSkill(",
    "                    target.Hp+=restored;\n                    UpdateHealthBar(target);",
    "                    target.Hp+=restored;\n                    UpdateHealthBar(target);\n"
    "                    PublishPassiveEvent(PassiveTrigger.AfterHeal, caster, target, restored);",
    "catalog ability heal event"
)
battle = replace_method_once(
    battle, "        private bool ApplyCatalogSignatureSkill(", "        private void ApplyPlayerControl(",
    "                wounded.Hp+=restored; UpdateHealthBar(wounded);",
    "                wounded.Hp+=restored; UpdateHealthBar(wounded);\n"
    "                PublishPassiveEvent(PassiveTrigger.AfterHeal, caster, wounded, restored);",
    "migrated signature heal event"
)
battle = replace_method_once(
    battle, "        private bool ExecuteSignatureSkill(", "        private void ApplyPlayerControl(",
    "                    wounded.Hp += restored; UpdateHealthBar(wounded);",
    "                    wounded.Hp += restored; UpdateHealthBar(wounded);\n"
    "                    PublishPassiveEvent(PassiveTrigger.AfterHeal, caster, wounded, restored);",
    "legacy signature heal event"
)
battle = replace_method_once(
    battle, "        private void PlayerAction(string action)", "        private bool ExecuteSignatureSkill(",
    "                    wounded.Hp+=restored;UpdateHealthBar(wounded);",
    "                    wounded.Hp+=restored;UpdateHealthBar(wounded);\n"
    "                    PublishPassiveEvent(PassiveTrigger.AfterHeal, active, wounded, restored);",
    "starter heal event"
)
battle = replace_method_once(
    battle, "        private bool TryEnemySpecialAction(", "        private void CheckBossPhase(",
    "                wounded.Hp += amount;\n                UpdateHealthBar(wounded);",
    "                wounded.Hp += amount;\n                UpdateHealthBar(wounded);\n"
    "                PublishPassiveEvent(PassiveTrigger.AfterHeal, enemy, wounded, amount);",
    "enemy special heal event"
)
battle = replace_method_once(
    battle, "        private void ExecuteBossAbility(", "        private void PlayerAction(string action)",
    "                    target.Hp += restored;\n                    UpdateHealthBar(target);",
    "                    target.Hp += restored;\n                    UpdateHealthBar(target);\n"
    "                    PublishPassiveEvent(PassiveTrigger.AfterHeal, boss, target, restored);",
    "boss regeneration heal event"
)

# Existing effect application is generalized to the passive owner's side.
effect_start = battle.find("        private bool ApplyAbilityEffect(")
effect_end = battle.find("        private bool ApplyCatalogSignatureSkill(", effect_start)
if effect_start < 0 or effect_end < 0:
    raise SystemExit("Passive integration: ApplyAbilityEffect method not found")
effect_method = battle[effect_start:effect_end]
effect_method = replace_once(effect_method,
    "if(!target.IsAlly || target.Hp>=target.MaxHp)",
    "if(target.IsAlly != caster.IsAlly || target.Hp>=target.MaxHp)",
    "healing team validation"
)
support_guard = "if(!target.IsAlly) return false;"
if effect_method.count(support_guard) != 3:
    raise SystemExit("Passive integration: expected three support-team guards in ApplyAbilityEffect, found " + str(effect_method.count(support_guard)))
effect_method = effect_method.replace(support_guard, "if(target.IsAlly != caster.IsAlly) return false;")
effect_method = replace_once(effect_method,
    "if(target.IsAlly) return false;",
    "if(target.IsAlly == caster.IsAlly) return false;",
    "offensive target team validation"
)
battle = battle[:effect_start] + effect_method + battle[effect_end:]

runtime_code = r'''        [System.Serializable]
        private sealed class PassiveCatalogRoot
        {
            public int schemaVersion;
            public PassiveCatalogCreature[] creatures;
        }

        [System.Serializable]
        private sealed class PassiveCatalogCreature
        {
            public string id;
            public PassiveCatalogEntry[] passives;
        }

        [System.Serializable]
        private sealed class PassiveCatalogEntry
        {
            public string id;
            public string displayName;
            public string description;
            public string trigger;
            public string effect;
            public string targetRule;
            public float power = 1f;
            public int durationTurns;
            public int internalCooldownTurns;
            public float chance = 1f;
            public int maxActivationsPerBattle;
        }

        private sealed class BattlePassiveExecutionContext : IPassiveExecutionContext
        {
            private readonly BattlePrototype owner;
            public BattlePassiveExecutionContext(BattlePrototype battle) { owner = battle; }

            public bool CanTrigger(PassiveDefinition passive, object ownerObject, PassiveEvent passiveEvent)
            {
                var actor = ownerObject as Combatant;
                if (passive == null || actor == null || !actor.Alive || passiveEvent == null)
                    return false;
                return PassiveEventPolicy.IsOwnerRelevant(passiveEvent.Trigger, actor, passiveEvent,
                    candidate => candidate is Combatant unit ? (bool?)unit.IsAlly : null);
            }

            public bool TryApply(PassiveDefinition passive, object ownerObject, PassiveEvent passiveEvent)
            {
                var caster = ownerObject as Combatant;
                if (passive == null || caster == null || !caster.Alive || passiveEvent == null) return false;
                Combatant eventTarget = passiveEvent.Target as Combatant;
                if ((passiveEvent.Trigger == PassiveTrigger.BeforeDamage || passiveEvent.Trigger == PassiveTrigger.AfterDamage) &&
                    ReferenceEquals(caster, passiveEvent.Target))
                    eventTarget = passiveEvent.Source as Combatant;
                var target = owner.ResolvePassiveTarget(passive, caster, eventTarget);
                if (target == null || !target.Alive) return false;

                // Event magnitude is context information; PassiveDefinition.Power owns effect scaling.
                string previousSkillName = caster.SkillName;
                caster.SkillName = passive.DisplayName;
                try
                {
                    float secondaryPower = passive.Effect == AbilityEffect.ApplyBurn
                        ? Mathf.Max(1f, caster.Attack * passive.Power) : 0f;
                    return owner.ApplyAbilityEffect(caster, target, passive.Effect,
                        passive.Power, secondaryPower, passive.DurationTurns, false, 0f);
                }
                finally
                {
                    caster.SkillName = previousSkillName;
                }
            }

            public void Log(string message) { owner.WriteLog(message); }
        }

        private void InitializePassiveRuntime()
        {
            passiveEventBus.Clear();
            passiveStatesByOwner.Clear();
            passiveDeathEventsSent.Clear();
            passiveDispatchInProgress = false;
            drainingPassiveDeaths = false;
            passiveExecutionContext = new BattlePassiveExecutionContext(this);

            var definitionsByCreature = new System.Collections.Generic.Dictionary<string, System.Collections.Generic.List<PassiveDefinition>>(StringComparer.Ordinal);
            TextAsset asset = Resources.Load<TextAsset>("GLIKA_AbilityCatalog.v2");
            if (asset != null)
            {
                PassiveCatalogRoot catalog = JsonUtility.FromJson<PassiveCatalogRoot>(asset.text);
                if (catalog != null && catalog.schemaVersion == 2 && catalog.creatures != null)
                {
                    foreach (var creature in catalog.creatures)
                    {
                        if (creature == null || string.IsNullOrWhiteSpace(creature.id) || creature.passives == null) continue;
                        var definitions = new System.Collections.Generic.List<PassiveDefinition>();
                        foreach (var entry in creature.passives)
                        {
                            if (entry == null) continue;
                            if (!PassiveDefinition.TryCreateFromCatalog(entry.id, entry.displayName, entry.description,
                                entry.trigger, entry.effect, entry.targetRule, entry.power, entry.durationTurns,
                                entry.internalCooldownTurns, entry.chance, entry.maxActivationsPerBattle,
                                out PassiveDefinition definition, out string error))
                            {
                                Debug.LogWarning("[GLIKA] Passive rejected for " + creature.id + ": " + error);
                                continue;
                            }
                            definitions.Add(definition);
                        }
                        if (definitions.Count > 0) definitionsByCreature[creature.id] = definitions;
                    }
                }
                else Debug.LogWarning("[GLIKA] Passive catalog has an unsupported schema or empty creature list.");
            }
            else Debug.LogWarning("[GLIKA] GLIKA_AbilityCatalog.v2 resource is missing; battle passives remain inactive.");

            foreach (Combatant unit in allies.Concat(enemies))
            {
                if (unit == null) continue;
                string creatureId = string.IsNullOrEmpty(unit.CreatureId) ? unit.Name : unit.CreatureId;
                if (!definitionsByCreature.TryGetValue(creatureId, out var definitions)) continue;
                var states = new System.Collections.Generic.List<PassiveRuntimeState>();
                foreach (PassiveDefinition definition in definitions)
                {
                    var state = new PassiveRuntimeState(definition.Id);
                    passiveEventBus.Register(unit, definition, state);
                    states.Add(state);
                }
                if (states.Count > 0) passiveStatesByOwner[unit] = states;
            }

            PublishPassiveEvent(PassiveTrigger.BattleStart, null, null, 1f);
        }

        private Combatant ResolvePassiveTarget(PassiveDefinition passive, Combatant caster, Combatant selected)
        {
            if (passive == null || caster == null) return null;
            var alliesOnSide = caster.IsAlly ? allies : enemies;
            var enemiesOnSide = caster.IsAlly ? enemies : allies;
            return PassiveTargetResolver.Resolve(passive.TargetRule, caster, selected,
                alliesOnSide.Cast<object>(), enemiesOnSide.Cast<object>(),
                candidate => ((Combatant)candidate).Alive,
                candidate => ((Combatant)candidate).Hp,
                candidate => ((Combatant)candidate).MaxHp) as Combatant;
        }

        private void TickPassiveOwner(Combatant owner)
        {
            if (owner == null || !passiveStatesByOwner.TryGetValue(owner, out var states)) return;
            foreach (PassiveRuntimeState state in states) state.TickTurn();
        }

        private int PublishPassiveEvent(PassiveTrigger trigger, Combatant source, Combatant target, float magnitude)
        {
            if (passiveEventBus == null || passiveExecutionContext == null || passiveDispatchInProgress)
                return 0;
            int activated = 0;
            passiveDispatchInProgress = true;
            try
            {
                activated = passiveEventBus.Publish(new PassiveEvent
                {
                    Trigger = trigger, Source = source, Target = target, Magnitude = magnitude
                }, passiveExecutionContext);
            }
            finally
            {
                passiveDispatchInProgress = false;
            }
            if (!drainingPassiveDeaths) DispatchPassiveDeathEvents(source);
            return activated;
        }

        private void DispatchPassiveDeathEvents(Combatant source)
        {
            if (drainingPassiveDeaths || passiveDispatchInProgress || passiveExecutionContext == null) return;
            drainingPassiveDeaths = true;
            try
            {
                int safetyLimit = allies.Count + enemies.Count;
                for (int i = 0; i < safetyLimit; i++)
                {
                    Combatant dead = allies.Concat(enemies)
                        .FirstOrDefault(x => x != null && !x.Alive && !passiveDeathEventsSent.Contains(x));
                    if (dead == null) break;
                    if (!passiveDeathEventsSent.TryMark(dead)) break;
                    passiveDispatchInProgress = true;
                    try
                    {
                        passiveEventBus.Publish(new PassiveEvent
                        {
                            Trigger = dead.IsAlly ? PassiveTrigger.AllyDeath : PassiveTrigger.EnemyDeath,
                            Source = source, Target = dead, Magnitude = 0f
                        }, passiveExecutionContext);
                    }
                    finally
                    {
                        passiveDispatchInProgress = false;
                    }
                }
            }
            finally
            {
                drainingPassiveDeaths = false;
            }
        }

'''
battle = replace_once(battle, "        private void ApplyPlayerControl(Combatant target, bool freeze, int duration = 1)", runtime_code + "        private void ApplyPlayerControl(Combatant target, bool freeze, int duration = 1)", "passive runtime implementation")

required = (
    "InitializePassiveRuntime();", "PassiveTrigger.BattleStart", "PassiveTrigger.TurnStart",
    "PassiveTrigger.TurnEnd", "PassiveTrigger.BeforeAttack", "PassiveTrigger.AfterAttack",
    "PassiveTrigger.BeforeDamage", "PassiveTrigger.AfterDamage", "PassiveTrigger.AfterHeal",
    "PassiveTrigger.AllyDeath", "PassiveTrigger.EnemyDeath",
    "PassiveDefinition.TryCreateFromCatalog", "passiveEventBus.Register(unit, definition, state)",
    "passiveEventBus.Publish", "passiveStatesByOwner", "TickPassiveOwner(active)",
    "passiveDispatchInProgress", "DispatchPassiveDeathEvents"
)
missing = [marker for marker in required if marker not in battle]
if missing:
    raise SystemExit("Passive integration postconditions failed: " + ", ".join(missing))

# Regression coverage: owner-scoped state and failed applications must remain independent.
TEST_SOURCE_TEXT = "using System;\nusing System.Collections.Generic;\nusing NUnit.Framework;\nusing Glika.Summoners;\n\nnamespace Glika.Summoners.Tests\n{\n    public sealed class PassiveRuntimePlayModeTests\n    {\n        private sealed class Actor\n        {\n            public bool IsAlly;\n            public bool Alive = true;\n            public int Hp;\n            public int MaxHp;\n            public Actor(bool ally, int hp = 100, int maxHp = 100)\n            {\n                IsAlly = ally;\n                Hp = hp;\n                MaxHp = maxHp;\n            }\n        }\n\n        private sealed class RecordingContext : IPassiveExecutionContext\n        {\n            public readonly List<object> AppliedOwners = new List<object>();\n            public bool ApplyResult = true;\n            public bool CanTrigger(PassiveDefinition passive, object owner, PassiveEvent passiveEvent)\n            {\n                return PassiveEventPolicy.IsOwnerRelevant(passive.Trigger, owner, passiveEvent, TeamOf);\n            }\n            public bool TryApply(PassiveDefinition passive, object owner, PassiveEvent passiveEvent)\n            {\n                AppliedOwners.Add(owner);\n                return ApplyResult;\n            }\n            public void Log(string message) { }\n        }\n\n        private static bool? TeamOf(object value)\n        {\n            var actor = value as Actor;\n            return actor == null ? (bool?)null : actor.IsAlly;\n        }\n\n        private static PassiveDefinition CreatePassive(string id = \"test.passive\", string trigger = \"TurnStart\",\n            float chance = 1f, int cooldown = 0, int limit = 0)\n        {\n            PassiveDefinition definition;\n            string error;\n            bool created = PassiveDefinition.TryCreateFromCatalog(id, id, \"Test passive\", trigger,\n                \"Damage\", \"EnemySingle\", 1f, 0, cooldown, chance, limit, out definition, out error);\n            Assert.That(created, Is.True, error);\n            return definition;\n        }\n\n        private static PassiveEvent Event(PassiveTrigger trigger, object source = null, object target = null)\n        {\n            return new PassiveEvent { Trigger = trigger, Source = source, Target = target, Magnitude = 1f };\n        }\n\n        [Test]\n        public void EventPolicy_CoversAllTenLifecycleTriggers()\n        {\n            var ally = new Actor(true);\n            var allyMate = new Actor(true);\n            var enemy = new Actor(false);\n\n            Assert.IsTrue(PassiveEventPolicy.IsOwnerRelevant(PassiveTrigger.BattleStart, ally, Event(PassiveTrigger.BattleStart), TeamOf));\n            Assert.IsTrue(PassiveEventPolicy.IsOwnerRelevant(PassiveTrigger.TurnStart, ally, Event(PassiveTrigger.TurnStart, ally), TeamOf));\n            Assert.IsTrue(PassiveEventPolicy.IsOwnerRelevant(PassiveTrigger.BeforeAttack, ally, Event(PassiveTrigger.BeforeAttack, ally, enemy), TeamOf));\n            Assert.IsTrue(PassiveEventPolicy.IsOwnerRelevant(PassiveTrigger.AfterAttack, ally, Event(PassiveTrigger.AfterAttack, ally, enemy), TeamOf));\n            Assert.IsTrue(PassiveEventPolicy.IsOwnerRelevant(PassiveTrigger.BeforeDamage, enemy, Event(PassiveTrigger.BeforeDamage, ally, enemy), TeamOf));\n            Assert.IsTrue(PassiveEventPolicy.IsOwnerRelevant(PassiveTrigger.AfterDamage, ally, Event(PassiveTrigger.AfterDamage, ally, enemy), TeamOf));\n            Assert.IsTrue(PassiveEventPolicy.IsOwnerRelevant(PassiveTrigger.AfterHeal, allyMate, Event(PassiveTrigger.AfterHeal, ally, allyMate), TeamOf));\n            Assert.IsTrue(PassiveEventPolicy.IsOwnerRelevant(PassiveTrigger.AllyDeath, allyMate, Event(PassiveTrigger.AllyDeath, enemy, ally), TeamOf));\n            Assert.IsTrue(PassiveEventPolicy.IsOwnerRelevant(PassiveTrigger.EnemyDeath, ally, Event(PassiveTrigger.EnemyDeath, allyMate, enemy), TeamOf));\n            Assert.IsTrue(PassiveEventPolicy.IsOwnerRelevant(PassiveTrigger.TurnEnd, ally, Event(PassiveTrigger.TurnEnd, ally), TeamOf));\n\n            Assert.IsFalse(PassiveEventPolicy.IsOwnerRelevant(PassiveTrigger.TurnStart, allyMate, Event(PassiveTrigger.TurnStart, ally), TeamOf));\n            Assert.IsFalse(PassiveEventPolicy.IsOwnerRelevant(PassiveTrigger.AllyDeath, enemy, Event(PassiveTrigger.AllyDeath, ally, allyMate), TeamOf));\n            Assert.IsFalse(PassiveEventPolicy.IsOwnerRelevant(PassiveTrigger.EnemyDeath, allyMate, Event(PassiveTrigger.EnemyDeath, ally, enemy), TeamOf));\n        }\n\n        [Test]\n        public void EventBus_DispatchesOnlyToOwnersParticipatingInTheEvent()\n        {\n            var ally = new Actor(true);\n            var allyMate = new Actor(true);\n            var passive = CreatePassive();\n            var bus = new PassiveEventBus(() => 0.1f);\n            var stateA = new PassiveRuntimeState(passive.Id);\n            var stateB = new PassiveRuntimeState(passive.Id);\n            var context = new RecordingContext();\n\n            bus.Register(ally, passive, stateA);\n            bus.Register(allyMate, passive, stateB);\n            bus.Register(ally, passive, stateA);\n\n            int count = bus.Publish(Event(PassiveTrigger.TurnStart, ally), context);\n\n            Assert.AreEqual(1, count);\n            Assert.AreEqual(1, context.AppliedOwners.Count);\n            Assert.AreSame(ally, context.AppliedOwners[0]);\n        }\n\n        [Test]\n        public void EventBus_KeepsRuntimeStateIndependentForOwnersSharingPassiveId()\n        {\n            var ownerA = new Actor(true);\n            var ownerB = new Actor(false);\n            var passive = CreatePassive(trigger: \"BattleStart\", cooldown: 2);\n            var bus = new PassiveEventBus(() => 0.1f);\n            var stateA = new PassiveRuntimeState(passive.Id);\n            var stateB = new PassiveRuntimeState(passive.Id);\n            var context = new RecordingContext();\n            bus.Register(ownerA, passive, stateA);\n            bus.Register(ownerB, passive, stateB);\n\n            Assert.AreEqual(2, bus.Publish(Event(PassiveTrigger.BattleStart), context));\n            Assert.AreEqual(1, stateA.Activations);\n            Assert.AreEqual(1, stateB.Activations);\n            Assert.AreEqual(2, stateA.CooldownRemaining);\n            Assert.AreEqual(2, stateB.CooldownRemaining);\n\n            stateA.TickTurn();\n            Assert.AreEqual(1, stateA.CooldownRemaining);\n            Assert.AreEqual(2, stateB.CooldownRemaining);\n            Assert.AreEqual(1, stateA.Activations);\n            Assert.AreEqual(1, stateB.Activations);\n        }\n\n        [Test]\n        public void EventBus_FailedEffectDoesNotConsumeActivationOrCooldown()\n        {\n            var owner = new Actor(true);\n            var passive = CreatePassive(cooldown: 3);\n            var bus = new PassiveEventBus(() => 0.1f);\n            var state = new PassiveRuntimeState(passive.Id);\n            var context = new RecordingContext { ApplyResult = false };\n            bus.Register(owner, passive, state);\n\n            Assert.AreEqual(0, bus.Publish(Event(PassiveTrigger.TurnStart, owner), context));\n            Assert.AreEqual(0, state.Activations);\n            Assert.AreEqual(0, state.CooldownRemaining);\n\n            context.ApplyResult = true;\n            Assert.AreEqual(1, bus.Publish(Event(PassiveTrigger.TurnStart, owner), context));\n            Assert.AreEqual(1, state.Activations);\n            Assert.AreEqual(3, state.CooldownRemaining);\n        }\n\n        [Test]\n        public void EventBus_EnforcesInternalCooldownOnOwnerTurns()\n        {\n            var owner = new Actor(true);\n            var passive = CreatePassive(cooldown: 2);\n            var bus = new PassiveEventBus(() => 0.1f);\n            var state = new PassiveRuntimeState(passive.Id);\n            var context = new RecordingContext();\n            bus.Register(owner, passive, state);\n\n            Assert.AreEqual(1, bus.Publish(Event(PassiveTrigger.TurnStart, owner), context));\n            Assert.AreEqual(0, bus.Publish(Event(PassiveTrigger.TurnStart, owner), context));\n            state.TickTurn();\n            Assert.AreEqual(0, bus.Publish(Event(PassiveTrigger.TurnStart, owner), context));\n            state.TickTurn();\n            Assert.AreEqual(1, bus.Publish(Event(PassiveTrigger.TurnStart, owner), context));\n        }\n\n        [Test]\n        public void EventBus_UsesDeterministicChanceSource()\n        {\n            var owner = new Actor(true);\n            var passive = CreatePassive(chance: 0.25f);\n            var context = new RecordingContext();\n            var rejected = new PassiveEventBus(() => 0.9f);\n            rejected.Register(owner, passive, new PassiveRuntimeState(passive.Id));\n            Assert.AreEqual(0, rejected.Publish(Event(PassiveTrigger.TurnStart, owner), context));\n\n            var accepted = new PassiveEventBus(() => 0.1f);\n            accepted.Register(owner, passive, new PassiveRuntimeState(passive.Id));\n            Assert.AreEqual(1, accepted.Publish(Event(PassiveTrigger.TurnStart, owner), context));\n\n            var zeroChance = new PassiveEventBus(() => 0f);\n            var never = CreatePassive(chance: 0f);\n            zeroChance.Register(owner, never, new PassiveRuntimeState(never.Id));\n            Assert.AreEqual(0, zeroChance.Publish(Event(PassiveTrigger.TurnStart, owner), context));\n\n            var certain = new PassiveEventBus(() => 1f);\n            var always = CreatePassive(chance: 1f);\n            certain.Register(owner, always, new PassiveRuntimeState(always.Id));\n            Assert.AreEqual(1, certain.Publish(Event(PassiveTrigger.TurnStart, owner), context));\n        }\n\n        [Test]\n        public void EventBus_EnforcesPerBattleActivationLimit()\n        {\n            var owner = new Actor(true);\n            var passive = CreatePassive(limit: 1);\n            var bus = new PassiveEventBus(() => 0.1f);\n            var context = new RecordingContext();\n            bus.Register(owner, passive, new PassiveRuntimeState(passive.Id));\n\n            Assert.AreEqual(1, bus.Publish(Event(PassiveTrigger.TurnStart, owner), context));\n            Assert.AreEqual(0, bus.Publish(Event(PassiveTrigger.TurnStart, owner), context));\n        }\n\n        [Test]\n        public void TargetResolver_UsesValidSelectedTargetsAndSafeFallbacks()\n        {\n            var caster = new Actor(true, 90, 100);\n            var ally = new Actor(true, 40, 100);\n            var lowest = new Actor(true, 10, 100);\n            var enemy = new Actor(false, 50, 100);\n            var deadEnemy = new Actor(false, 0, 100) { Alive = false };\n\n            Func<object, bool> alive = value => ((Actor)value).Alive;\n            Func<object, int> hp = value => ((Actor)value).Hp;\n            Func<object, int> maxHp = value => ((Actor)value).MaxHp;\n            object resolved;\n\n            resolved = PassiveTargetResolver.Resolve(AbilityTargetRule.EnemySingle, caster, enemy,\n                new object[] { caster, ally, lowest }, new object[] { enemy, deadEnemy }, alive, hp, maxHp);\n            Assert.AreSame(enemy, resolved);\n            resolved = PassiveTargetResolver.Resolve(AbilityTargetRule.EnemySingle, caster, deadEnemy,\n                new object[] { caster, ally, lowest }, new object[] { deadEnemy, enemy }, alive, hp, maxHp);\n            Assert.AreSame(enemy, resolved);\n            resolved = PassiveTargetResolver.Resolve(AbilityTargetRule.AllySingle, caster, ally,\n                new object[] { caster, ally, lowest }, new object[] { enemy }, alive, hp, maxHp);\n            Assert.AreSame(ally, resolved);\n            resolved = PassiveTargetResolver.Resolve(AbilityTargetRule.AllyLowestHpRatio, caster, null,\n                new object[] { caster, ally, lowest }, new object[] { enemy }, alive, hp, maxHp);\n            Assert.AreSame(lowest, resolved);\n            resolved = PassiveTargetResolver.Resolve(AbilityTargetRule.Self, caster, enemy,\n                new object[] { caster, ally }, new object[] { enemy }, alive, hp, maxHp);\n            Assert.AreSame(caster, resolved);\n            resolved = PassiveTargetResolver.Resolve(AbilityTargetRule.SelfOrAlly, caster, enemy,\n                new object[] { caster, ally }, new object[] { enemy }, alive, hp, maxHp);\n            Assert.AreSame(caster, resolved);\n            resolved = PassiveTargetResolver.Resolve(AbilityTargetRule.SelfOrAlly, caster, ally,\n                new object[] { caster, ally }, new object[] { enemy }, alive, hp, maxHp);\n            Assert.AreSame(ally, resolved);\n        }\n\n        [Test]\n        public void DeathTracker_EmitsEachCombatantDeathOnlyOncePerBattle()\n        {\n            var dead = new Actor(false, 0, 100) { Alive = false };\n            var tracker = new PassiveDeathEventTracker();\n\n            Assert.IsTrue(tracker.TryMark(dead));\n            Assert.IsFalse(tracker.TryMark(dead));\n            Assert.IsTrue(tracker.Contains(dead));\n            tracker.Clear();\n            Assert.IsFalse(tracker.Contains(dead));\n            Assert.IsTrue(tracker.TryMark(dead));\n        }\n\n        [Test]\n        public void CatalogFactory_RejectsUnsupportedEffectAndInvalidChance()\n        {\n            PassiveDefinition definition;\n            string error;\n            Assert.IsFalse(PassiveDefinition.TryCreateFromCatalog(\"bad.effect\", \"Bad\", \"Test\",\n                \"TurnStart\", \"DebuffAttack\", \"EnemySingle\", 1f, 1, 0, 1f, 0, out definition, out error));\n            Assert.IsFalse(PassiveDefinition.TryCreateFromCatalog(\"bad.chance\", \"Bad\", \"Test\",\n                \"TurnStart\", \"Damage\", \"EnemySingle\", 1f, 0, 0, 1.1f, 0, out definition, out error));\n        }\n    }\n}\n"


TEST_DIRECTORY = PROJECT / "Assets/Tests/PlayMode"
TEST_ASSEMBLY = TEST_DIRECTORY / "GLIKA.Summoners.PlayModeTests.asmdef"
if not TEST_ASSEMBLY.is_file():
    raise SystemExit("Passive integration: PlayMode test assembly definition is missing")
test_assembly = json.loads(TEST_ASSEMBLY.read_text(encoding="utf-8"))
test_references = list(test_assembly.get("references", []))
if "GLIKA.Summoners.Abilities" not in test_references:
    test_references.append("GLIKA.Summoners.Abilities")
test_assembly["references"] = test_references
TEST_ASSEMBLY.write_text(json.dumps(test_assembly, indent=2) + chr(10), encoding="utf-8")
(TEST_DIRECTORY / "PassiveRuntimePlayModeTests.cs").write_text(TEST_SOURCE_TEXT, encoding="utf-8")

BATTLE.write_text(battle, encoding="utf-8")
print("Installed catalog-backed passive loading, registration, cooldown state and ten battle lifecycle triggers.")
print("Unsupported passive effects/target rules fail closed; passive-generated events are non-reentrant and death events are drained safely.")
import runpy
runpy.run_path(str(Path(__file__).resolve().parent / "ApplyMatrixPresentation.py"), run_name="__main__")
