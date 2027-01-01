#!/usr/bin/env python3
"""Wire catalog passives into the battle lifecycle in the disposable Unity copy."""
from pathlib import Path
import re

ROOT = Path("GLIKA-SUMMONERS-UNITY/Assets/_Project/Scripts")
BATTLE = ROOT / "Battle/BattlePrototype.cs"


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
        private readonly System.Collections.Generic.HashSet<Combatant> passiveDeathEventsSent =
            new System.Collections.Generic.HashSet<Combatant>();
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

                switch (passiveEvent.Trigger)
                {
                    case PassiveTrigger.BattleStart:
                        return true;
                    case PassiveTrigger.TurnStart:
                    case PassiveTrigger.TurnEnd:
                    case PassiveTrigger.BeforeAttack:
                    case PassiveTrigger.AfterAttack:
                        return ReferenceEquals(actor, passiveEvent.Source);
                    case PassiveTrigger.BeforeDamage:
                    case PassiveTrigger.AfterDamage:
                    case PassiveTrigger.AfterHeal:
                        return ReferenceEquals(actor, passiveEvent.Source) ||
                               ReferenceEquals(actor, passiveEvent.Target);
                    case PassiveTrigger.AllyDeath:
                        return passiveEvent.Target is Combatant allyDead && allyDead.IsAlly == actor.IsAlly;
                    case PassiveTrigger.EnemyDeath:
                        return passiveEvent.Target is Combatant enemyDead && enemyDead.IsAlly != actor.IsAlly;
                    default:
                        return false;
                }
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
            switch (passive.TargetRule)
            {
                case AbilityTargetRule.Self:
                    return caster;
                case AbilityTargetRule.EnemySingle:
                    return selected != null && selected.Alive && selected.IsAlly != caster.IsAlly
                        ? selected : enemiesOnSide.FirstOrDefault(x => x.Alive);
                case AbilityTargetRule.AllySingle:
                    return selected != null && selected.Alive && selected.IsAlly == caster.IsAlly
                        ? selected : alliesOnSide.FirstOrDefault(x => x.Alive);
                case AbilityTargetRule.AllyLowestHpRatio:
                    return alliesOnSide.Where(x => x.Alive && x.Hp < x.MaxHp)
                        .OrderBy(x => (float)x.Hp / x.MaxHp).FirstOrDefault();
                case AbilityTargetRule.SelfOrAlly:
                    return selected != null && selected.Alive && selected.IsAlly == caster.IsAlly
                        ? selected : caster;
                default:
                    return null;
            }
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
                    passiveDeathEventsSent.Add(dead);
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

BATTLE.write_text(battle, encoding="utf-8")
print("Installed catalog-backed passive loading, registration, cooldown state and ten battle lifecycle triggers.")
print("Unsupported passive effects/target rules fail closed; passive-generated events are non-reentrant and death events are drained safely.")
