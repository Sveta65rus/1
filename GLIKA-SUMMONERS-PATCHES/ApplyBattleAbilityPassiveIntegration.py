#!/usr/bin/env python3
"""Integrate configured active abilities and passive events into the generated battle runtime.

Runs only against the disposable Unity copy, after ApplyCreatureArt.py has installed
AbilityContract/AbilityRuntime/PassiveEventBus and generated BattlePrototype.
"""
from pathlib import Path

PROJECT = Path("GLIKA-SUMMONERS-UNITY")
CREATURE = PROJECT / "Assets/_Project/Scripts/Creatures/CreatureDefinition.cs"
BATTLE = PROJECT / "Assets/_Project/Scripts/Battle/BattlePrototype.cs"

def read(path):
    if not path.is_file():
        raise SystemExit("BattleAbilityPassive: required generated file missing: " + str(path))
    return path.read_text(encoding="utf-8")

def write(path, content):
    path.write_text(content, encoding="utf-8")

def once(source, old, new, label):
    count = source.count(old)
    if count == 0 and new in source:
        return source
    if count != 1:
        raise SystemExit("BattleAbilityPassive: expected one anchor for " + label + ", found " + str(count))
    return source.replace(old, new, 1)

creature = read(CREATURE)
creature = once(creature, "using UnityEngine;", "using System;\nusing UnityEngine;", "CreatureDefinition using")
creature = once(
    creature,
    "        [SerializeField] private SkillDefinition signatureSkill;",
    "        [SerializeField] private SkillDefinition signatureSkill;\n"
    "        [SerializeField] private AbilityDefinition[] abilities = new AbilityDefinition[0];\n"
    "        [SerializeField] private PassiveDefinition[] passives = new PassiveDefinition[0];",
    "serialized ability/passive fields")
creature = once(
    creature,
    "        public SkillDefinition SignatureSkill => signatureSkill;",
    "        public SkillDefinition SignatureSkill => signatureSkill;\n"
    "        public AbilityDefinition[] Abilities => abilities ?? Array.Empty<AbilityDefinition>();\n"
    "        public PassiveDefinition[] Passives => passives ?? Array.Empty<PassiveDefinition>();",
    "ability/passive accessors")
write(CREATURE, creature)

battle = read(BATTLE)
battle = once(
    battle,
    "            public AbilityRuntimeState AbilityState;",
    "            public AbilityRuntimeState AbilityState;\n"
    "            public readonly Dictionary<string, PassiveRuntimeState> PassiveStates = new Dictionary<string, PassiveRuntimeState>(StringComparer.Ordinal);",
    "combatant passive runtime state")
battle = once(
    battle,
    "        private bool battleStarted;",
    "        private bool battleStarted;\n"
    "        private readonly PassiveEventBus passiveEventBus = new PassiveEventBus();\n"
    "        private bool passiveBattleStartPublished;\n"
    "        private bool dispatchingPassiveEffects;",
    "battle passive event state")

# Use the first configured active ability when present; preserve legacy signature-skill fallback.
battle = once(
    battle,
    "            AbilityDefinition definition=AbilityDefinition.FromLegacySignatureSkill(\n"
    "                abilityId,caster.SkillName,caster.SkillEffect,caster.SkillPower,caster.SkillCooldownTurns,\n"
    "                caster.SkillTargetRule,caster.SkillDurationTurns,caster.SkillSecondaryPower,\n"
    "                caster.SkillChainToNextEnemy,caster.SkillChainDamageRatio);",
    "            AbilityDefinition definition=caster.Definition != null\n"
    "                ? caster.Definition.Abilities.FirstOrDefault(x=>x!=null && x.Kind==AbilityKind.Active)\n"
    "                : null;\n"
    "            if(definition==null)\n"
    "                definition=AbilityDefinition.FromLegacySignatureSkill(\n"
    "                    abilityId,caster.SkillName,caster.SkillEffect,caster.SkillPower,caster.SkillCooldownTurns,\n"
    "                    caster.SkillTargetRule,caster.SkillDurationTurns,caster.SkillSecondaryPower,\n"
    "                    caster.SkillChainToNextEnemy,caster.SkillChainDamageRatio);",
    "configured active ability selection")
battle = once(
    battle,
    "            if(caster.AbilityState==null) caster.AbilityState=new AbilityRuntimeState(definition.Id);",
    "            if(caster.AbilityState==null || !string.Equals(caster.AbilityState.AbilityId,definition.Id,StringComparison.Ordinal))\n"
    "                caster.AbilityState=new AbilityRuntimeState(definition.Id);",
    "ability state keyed to selected ability")

# Expand target resolution to the full contract while keeping maxTargets authoritative.
battle = once(
    battle,
    "                Combatant resolved=null;\n"
    "                switch(rule)\n"
    "                {\n"
    "                    case AbilityTargetRule.EnemySingle:\n"
    "                        resolved=selected!=null && selected.Alive && !selected.IsAlly ? selected : owner.enemies.FirstOrDefault(x=>x.Alive);\n"
    "                        break;\n"
    "                    case AbilityTargetRule.AllyLowestHpRatio:\n"
    "                        resolved=owner.allies.Where(x=>x.Alive && x.Hp<x.MaxHp).OrderBy(x=>(float)x.Hp/x.MaxHp).FirstOrDefault();\n"
    "                        break;\n"
    "                    case AbilityTargetRule.SelfOrAlly:\n"
    "                        resolved=selected!=null && selected.Alive && selected.IsAlly ? selected : caster;\n"
    "                        break;\n"
    "                    default: return false;\n"
    "                }\n"
    "                if(resolved==null) return false;\n"
    "                targets.Add(resolved);\n"
    "                return true;",
    "                var friendly=caster.IsAlly ? owner.allies : owner.enemies;\n"
    "                var opponents=caster.IsAlly ? owner.enemies : owner.allies;\n"
    "                IEnumerable<Combatant> resolved;\n"
    "                switch(rule)\n"
    "                {\n"
    "                    case AbilityTargetRule.Self:\n"
    "                        resolved=new[]{caster}; break;\n"
    "                    case AbilityTargetRule.EnemySingle:\n"
    "                        resolved=new[]{selected!=null && selected.Alive && selected.IsAlly!=caster.IsAlly ? selected : opponents.FirstOrDefault(x=>x.Alive)}; break;\n"
    "                    case AbilityTargetRule.EnemyAll:\n"
    "                    case AbilityTargetRule.AllEnemies:\n"
    "                        resolved=opponents.Where(x=>x.Alive); break;\n"
    "                    case AbilityTargetRule.AllySingle:\n"
    "                        resolved=new[]{selected!=null && selected.Alive && selected.IsAlly==caster.IsAlly ? selected : caster}; break;\n"
    "                    case AbilityTargetRule.AllyLowestHpRatio:\n"
    "                        resolved=new[]{friendly.Where(x=>x.Alive && x.Hp<x.MaxHp).OrderBy(x=>(float)x.Hp/x.MaxHp).FirstOrDefault()}; break;\n"
    "                    case AbilityTargetRule.AllyAll:\n"
    "                    case AbilityTargetRule.AllAllies:\n"
    "                        resolved=friendly.Where(x=>x.Alive); break;\n"
    "                    case AbilityTargetRule.SelfOrAlly:\n"
    "                        resolved=new[]{selected!=null && selected.Alive && selected.IsAlly==caster.IsAlly ? selected : caster}; break;\n"
    "                    case AbilityTargetRule.AnySingle:\n"
    "                        resolved=new[]{selected!=null && selected.Alive ? selected : opponents.FirstOrDefault(x=>x.Alive) ?? friendly.FirstOrDefault(x=>x.Alive)}; break;\n"
    "                    default: return false;\n"
    "                }\n"
    "                int targetLimit=(rule==AbilityTargetRule.EnemyAll || rule==AbilityTargetRule.AllEnemies || rule==AbilityTargetRule.AllyAll || rule==AbilityTargetRule.AllAllies) ? 8 : maxTargets;\n"
    "                foreach(var item in resolved.Where(x=>x!=null && x.Alive).Take(targetLimit)) targets.Add(item);\n"
    "                return targets.Count>0;",
    "active target rule resolution")

# Configured active abilities must not depend on the legacy SkillEffect string.
battle = once(
    battle,
    'else if(action=="skill" && !string.IsNullOrEmpty(active.SkillEffect))',
    'else if(action=="skill" && (active.Definition != null && active.Definition.Abilities.Any(x=>x!=null && x.Kind==AbilityKind.Active) || !string.IsNullOrEmpty(active.SkillEffect)))',
    "configured ability action dispatch")
battle = once(
    battle,
    "if(caster==null || string.IsNullOrEmpty(caster.SkillEffect)) return false;",
    "if(caster==null) return false;",
    "configured ability execution guard")

battle = once(
    battle,
    "            public int SkillCooldownTurns, SkillDurationTurns, SkillSecondaryPower, BuffTurns, BuffAttackBonus;",
    "            public int SkillCooldownTurns, SkillDurationTurns, SkillSecondaryPower, BuffTurns, BuffAttackBonus, DebuffTurns, DebuffAttackPenalty;",
    "debuff runtime state")
battle = once(
    battle,
    "case AbilityEffect.Cleanse:\n                {",
    "case AbilityEffect.DebuffAttack:\n"
    "                {\n"
    "                    if(target.IsAlly==caster.IsAlly) return false;\n"
    "                    if(target.DebuffTurns>0) target.Attack+=target.DebuffAttackPenalty;\n"
    "                    int penalty=Mathf.Min(Mathf.Max(0,target.Attack-1),Mathf.Max(1,Mathf.RoundToInt(target.Attack*power)));\n"
    "                    if(penalty<=0) { target.DebuffTurns=0; target.DebuffAttackPenalty=0; return false; }\n"
    "                    target.DebuffAttackPenalty=penalty; target.DebuffTurns=duration;\n"
    "                    target.Attack=Mathf.Max(1,target.Attack-penalty);\n"
    "                    WriteLog(caster.Name+\" weakens \"+target.Name+\": -\"+penalty+\" ATK for \"+duration+\" turns.\");\n"
    "                    return true;\n"
    "                }\n"
    "                case AbilityEffect.Cleanse:\n"
    "                {",
    "debuff attack effect")
battle = once(
    battle,
    "if(active.AbilityState!=null){active.AbilityState.TickTurn();active.Cooldown=active.AbilityState.CooldownRemaining;}else if(active.Cooldown>0)active.Cooldown--;",
    "if(active.AbilityState!=null){active.AbilityState.TickTurn();active.Cooldown=active.AbilityState.CooldownRemaining;}else if(active.Cooldown>0)active.Cooldown--;\n"
    "            if(active.BuffTurns>0 && --active.BuffTurns==0){active.Attack=Mathf.Max(1,active.Attack-active.BuffAttackBonus);active.BuffAttackBonus=0;}\n"
    "            if(active.DebuffTurns>0 && --active.DebuffTurns==0){active.Attack+=active.DebuffAttackPenalty;active.DebuffAttackPenalty=0;}",
    "buff and debuff expiry on owner turn")

# Effects are evaluated relative to the caster's team, not hard-coded to player allies.
battle = once(battle,
    "if(!target.IsAlly || target.Hp>=target.MaxHp) return false;",
    "if(target.IsAlly!=caster.IsAlly || target.Hp>=target.MaxHp) return false;",
    "team-relative healing")
battle = once(battle,
    "case AbilityEffect.Shield:\n                {\n                    if(!target.IsAlly) return false;",
    "case AbilityEffect.Shield:\n                {\n                    if(target.IsAlly!=caster.IsAlly) return false;",
    "team-relative shielding")
battle = once(battle,
    "case AbilityEffect.BuffAttack:\n                {\n                    if(!target.IsAlly) return false;",
    "case AbilityEffect.BuffAttack:\n                {\n                    if(target.IsAlly!=caster.IsAlly) return false;",
    "team-relative attack buffs")
battle = once(battle,
    "case AbilityEffect.Cleanse:\n                {\n                    if(!target.IsAlly) return false;",
    "case AbilityEffect.Cleanse:\n                {\n                    if(target.IsAlly!=caster.IsAlly) return false;",
    "team-relative cleanse")
battle = once(battle,
    "case AbilityEffect.Damage:\n"
    "                case AbilityEffect.ApplyBurn:\n"
    "                case AbilityEffect.Freeze:\n"
    "                case AbilityEffect.Stun:\n"
    "                {\n"
    "                    if(target.IsAlly) return false;",
    "case AbilityEffect.Stun:\n                {\n                    if(target.IsAlly==caster.IsAlly) return false;",
    "team-relative hostile effects")

# Let enemy combatants use the same configured active-ability executor as player units.
battle = once(
    battle,
    "            if (enemy == null || enemy.IsBoss || enemy.EnemySkillCooldown > 0) return false;",
    "            if (enemy == null || enemy.IsBoss) return false;\n"
    "            var configuredEnemyAbility=enemy.Definition != null ? enemy.Definition.Abilities.FirstOrDefault(x=>x!=null && x.Kind==AbilityKind.Active) : null;\n"
    "            if(configuredEnemyAbility!=null)\n"
    "            {\n"
    "                if(enemy.Cooldown>0) return false;\n"
    "                if(ExecuteCatalogAbility(enemy,SelectEnemyTarget(enemy))) return true;\n"
    "            }\n"
    "            if(enemy.EnemySkillCooldown>0) return false;",
    "enemy configured active ability handoff")

# Register valid passive definitions as each combatant is created.
battle = once(
    battle,
    "Definition=spec.Definition,IsAlly=ally,IsBoss=isBoss,Lane=lane};",
    "Definition=spec.Definition,IsAlly=ally,IsBoss=isBoss,Lane=lane};\n"
    "            if (spec.Definition != null)\n"
    "            {\n"
    "                foreach (var passive in spec.Definition.Passives)\n"
    "                {\n"
    "                    if (passive == null) continue;\n"
    "                    string passiveError=null;\n"
    "                    if (!passive.IsValid(out passiveError)) { Debug.LogWarning(\"[GLIKA] Passive rejected for \" + spec.Name + \": \" + passiveError); continue; }\n"
    "                    var state=new PassiveRuntimeState(passive.Id);\n"
    "                    unit.PassiveStates[passive.Id]=state;\n"
    "                    passiveEventBus.Register(unit,passive,state);\n"
    "                }\n"
    "                var configured=spec.Definition.Abilities.FirstOrDefault(x=>x!=null && x.Kind==AbilityKind.Active);\n"
    "                if(configured!=null) unit.SkillName=configured.DisplayName;\n"
    "            }",
    "passive registration and configured skill label")

# Preserve AfterHeal triggers for legacy enemy and boss regeneration paths.
battle = once(
    battle,
    "                wounded.Hp += amount;\n"
    "                UpdateHealthBar(wounded);",
    "                wounded.Hp += amount;\n"
    "                UpdateHealthBar(wounded);\n"
    "                PublishPassiveEvent(PassiveTrigger.AfterHeal,enemy,wounded,amount);",
    "legacy enemy regeneration event")
battle = once(
    battle,
    "                    target.Hp += restored;\n"
    "                    UpdateHealthBar(target);",
    "                    target.Hp += restored;\n"
    "                    UpdateHealthBar(target);\n"
    "                    PublishPassiveEvent(PassiveTrigger.AfterHeal,boss,target,restored);",
    "boss regeneration event")

# Context resolves passive target rules against the event owner/team and dispatches through the same battle effect adapter.
passive_context = r'''        private sealed class BattlePassiveContext : IPassiveExecutionContext
        {
            private readonly BattlePrototype owner;
            public BattlePassiveContext(BattlePrototype battle) { owner=battle; }
            public bool IsRelevant(PassiveTrigger trigger, object passiveOwner, object sourceObject, object targetObject)
            {
                var unit=passiveOwner as Combatant;
                var source=sourceObject as Combatant;
                var target=targetObject as Combatant;
                if(unit==null || !unit.Alive) return false;
                switch(trigger)
                {
                    case PassiveTrigger.BattleStart: return true;
                    case PassiveTrigger.TurnStart:
                    case PassiveTrigger.TurnEnd:
                    case PassiveTrigger.BeforeAttack:
                    case PassiveTrigger.AfterAttack: return ReferenceEquals(unit,source);
                    case PassiveTrigger.BeforeDamage:
                    case PassiveTrigger.AfterDamage: return ReferenceEquals(unit,target);
                    case PassiveTrigger.AfterHeal: return ReferenceEquals(unit,source) || ReferenceEquals(unit,target);
                    case PassiveTrigger.AllyDeath: return target!=null && unit.IsAlly==target.IsAlly;
                    case PassiveTrigger.EnemyDeath: return target!=null && unit.IsAlly!=target.IsAlly;
                    default: return false;
                }
            }
            public bool TryApply(PassiveDefinition passive, object ownerObject, object eventTargetObject, float magnitude)
            {
                var caster=ownerObject as Combatant;
                var eventTarget=eventTargetObject as Combatant;
                if(passive==null || caster==null || !caster.Alive) return false;
                var friendly=caster.IsAlly ? owner.allies : owner.enemies;
                var opponents=caster.IsAlly ? owner.enemies : owner.allies;
                IEnumerable<Combatant> targets;
                switch(passive.TargetRule)
                {
                    case AbilityTargetRule.Self: targets=new[]{caster}; break;
                    case AbilityTargetRule.EnemySingle:
                        targets=new[]{eventTarget!=null && eventTarget.Alive && eventTarget.IsAlly!=caster.IsAlly ? eventTarget : opponents.FirstOrDefault(x=>x.Alive)}; break;
                    case AbilityTargetRule.EnemyAll:
                    case AbilityTargetRule.AllEnemies: targets=opponents.Where(x=>x.Alive); break;
                    case AbilityTargetRule.AllySingle:
                        targets=new[]{eventTarget!=null && eventTarget.Alive && eventTarget.IsAlly==caster.IsAlly ? eventTarget : caster}; break;
                    case AbilityTargetRule.AllyLowestHpRatio:
                        targets=new[]{friendly.Where(x=>x.Alive).OrderBy(x=>(float)x.Hp/x.MaxHp).FirstOrDefault()}; break;
                    case AbilityTargetRule.AllyAll:
                    case AbilityTargetRule.AllAllies: targets=friendly.Where(x=>x.Alive); break;
                    case AbilityTargetRule.SelfOrAlly:
                        targets=new[]{eventTarget!=null && eventTarget.Alive && eventTarget.IsAlly==caster.IsAlly ? eventTarget : caster}; break;
                    case AbilityTargetRule.AnySingle:
                        targets=new[]{eventTarget!=null && eventTarget.Alive ? eventTarget : opponents.FirstOrDefault(x=>x.Alive) ?? friendly.FirstOrDefault(x=>x.Alive)}; break;
                    default: return false;
                }
                bool applied=false;
                foreach(var target in targets.Where(x=>x!=null && x.Alive).Take(8))
                    applied |= owner.ApplyAbilityEffect(caster,target,passive.Effect,passive.Power,0f,passive.DurationTurns,false,0f);
                return applied;
            }
            public void Log(string message) { owner.WriteLog(message); }
        }

        private void PublishPassiveEvent(PassiveTrigger trigger, Combatant source, Combatant target, float magnitude=1f)
        {
            if(dispatchingPassiveEffects || passiveEventBus==null) return;
            dispatchingPassiveEffects=true;
            try { passiveEventBus.Publish(new PassiveEvent { Trigger=trigger, Source=source, Target=target, Magnitude=magnitude },new BattlePassiveContext(this)); }
            finally { dispatchingPassiveEffects=false; }
        }

'''
battle = once(
    battle,
    "        private sealed class BattleAbilityContext : IAbilityExecutionContext",
    passive_context + "        private sealed class BattleAbilityContext : IAbilityExecutionContext",
    "passive execution context")

# Publish battle and turn lifecycle events. Runtime cooldowns tick only on the owning unit's turn.
battle = once(
    battle,
    "            round++;AdvanceTurn();",
    "            if(!passiveBattleStartPublished)\n"
    "            {\n"
    "                passiveBattleStartPublished=true;\n"
    "                PublishPassiveEvent(PassiveTrigger.BattleStart,null,null);\n"
    "            }\n"
    "            round++;AdvanceTurn();",
    "battle start passive event")
battle = once(
    battle,
    "            active=turnQueue[0];",
    "            active=turnQueue[0];ClearTargetSelection();\n"
    "            foreach(var state in active.PassiveStates.Values) state.TickTurn();\n"
    "            PublishPassiveEvent(PassiveTrigger.TurnStart,active,active);",
    "turn start passive event")
battle = once(
    battle,
    "        private void EndTurn(){ClearTargetSelection();if(turnQueue.Count>0)turnQueue.RemoveAt(0);AdvanceTurn();}",
    "        private void EndTurn(){if(active!=null)PublishPassiveEvent(PassiveTrigger.TurnEnd,active,active);ClearTargetSelection();if(turnQueue.Count>0)turnQueue.RemoveAt(0);AdvanceTurn();}",
    "turn end passive event")

# Publish attack/damage/death events around the existing damage calculation.
battle = once(
    battle,
    "        private void DealDamage(Combatant source,Combatant target,int power,string action)\n        {\n            float multiplier = ElementMultiplier(source.Element, target.Element);",
    "        private void DealDamage(Combatant source,Combatant target,int power,string action)\n        {\n"
    "            if(source==null || target==null || !source.Alive || !target.Alive) return;\n"
    "            bool sourceWasAlive=source.Alive, wasAlive=target.Alive;\n"
    "            int attackBeforePassives=source.Attack;\n"
    "            PublishPassiveEvent(PassiveTrigger.BeforeAttack,source,target,power);\n"
    "            PublishPassiveEvent(PassiveTrigger.BeforeDamage,source,target,power);\n"
    "            if(!source.Alive || !target.Alive)\n"
    "            {\n"
    "                if(wasAlive && !target.Alive) PublishPassiveEvent(target.IsAlly?PassiveTrigger.AllyDeath:PassiveTrigger.EnemyDeath,source,target,power);\n"
    "                if(sourceWasAlive && !source.Alive) PublishPassiveEvent(source.IsAlly?PassiveTrigger.AllyDeath:PassiveTrigger.EnemyDeath,target,source,power);\n"
    "                return;\n"
    "            }\n"
    "            power=Mathf.Max(1,power+source.Attack-attackBeforePassives);\n"
    "            float multiplier = ElementMultiplier(source.Element, target.Element);",
    "before attack/damage events")
damage_hook = (
    "            PublishPassiveEvent(PassiveTrigger.AfterAttack,source,target,hpDamage);\n"
    "            PublishPassiveEvent(PassiveTrigger.AfterDamage,source,target,hpDamage);\n"
    "            if(wasAlive && !target.Alive) PublishPassiveEvent(target.IsAlly?PassiveTrigger.AllyDeath:PassiveTrigger.EnemyDeath,source,target,hpDamage);\n"
    "            if(sourceWasAlive && !source.Alive) PublishPassiveEvent(source.IsAlly?PassiveTrigger.AllyDeath:PassiveTrigger.EnemyDeath,target,source,hpDamage);"
)
localized_log = "            WriteLog(source.Name+\" \"+verb+\" \"+target.Name+\": \"+hpDamage+\" урона\"+(absorbed>0?\" (щит поглотил \"+absorbed+\").\":\".\")+affinity);"
legacy_log = "            WriteLog(source.Name+\" \"+action+\" \"+target.Name+\" for \"+hpDamage+\" damage\"+(absorbed>0?\" (\"+absorbed+\" shield absorbed).\":\".\" )+affinity);"
if damage_hook not in battle:
    if battle.count(localized_log) == 1:
        battle = battle.replace(localized_log, localized_log + "\n" + damage_hook, 1)
    elif battle.count(legacy_log) == 1:
        battle = battle.replace(legacy_log, legacy_log + "\n" + damage_hook, 1)
    else:
        raise SystemExit("BattleAbilityPassive: damage log anchor is missing or ambiguous")


# Burn is periodic damage and bypasses DealDamage; publish the same damage/death lifecycle.
battle = once(
    battle,
    "            if(active.BurnTurns>0)\n"
    "            {\n"
    "                active.Hp=Mathf.Max(0,active.Hp-active.BurnDamage);active.BurnTurns--;\n"
    "                UpdateHealthBar(active);\n"
    "                if(!active.Alive&&visuals.TryGetValue(active,out var burnt))burnt.transform.localScale=new Vector3(1,.08f,1);\n"
    "                WriteLog(active.Name+\" suffers \"+active.BurnDamage+\" burn damage.\");\n"
    "            }",
    "            if(active.BurnTurns>0)\n"
    "            {\n"
    "                int burnDamage=active.BurnDamage;\n"
    "                bool wasAlive=active.Alive;\n"
    "                PublishPassiveEvent(PassiveTrigger.BeforeDamage,null,active,burnDamage);\n"
    "                if(wasAlive && !active.Alive)\n"
    "                    PublishPassiveEvent(active.IsAlly?PassiveTrigger.AllyDeath:PassiveTrigger.EnemyDeath,null,active,burnDamage);\n"
    "                else if(active.Alive && active.BurnTurns>0)\n"
    "                {\n"
    "                    active.Hp=Mathf.Max(0,active.Hp-burnDamage);active.BurnTurns--;\n"
    "                    UpdateHealthBar(active);\n"
    "                    if(!active.Alive&&visuals.TryGetValue(active,out var burnt))burnt.transform.localScale=new Vector3(1,.08f,1);\n"
    "                    WriteLog(active.Name+\" suffers \"+burnDamage+\" burn damage.\");\n"
    "                    PublishPassiveEvent(PassiveTrigger.AfterDamage,null,active,burnDamage);\n"
    "                    if(wasAlive && !active.Alive) PublishPassiveEvent(active.IsAlly?PassiveTrigger.AllyDeath:PassiveTrigger.EnemyDeath,null,active,burnDamage);\n"
    "                }\n"
    "            }",
    "burn damage passive and death events")

# Publish successful heal events from the common ability effect dispatcher.
battle = once(
    battle,
    "                    target.Hp+=restored;\n                    UpdateHealthBar(target);",
    "                    target.Hp+=restored;\n                    UpdateHealthBar(target);\n                    PublishPassiveEvent(PassiveTrigger.AfterHeal,caster,target,restored);",
    "after heal passive event")

# Reset registrations whenever a fresh combatant roster is built.
if "passiveBattleStartPublished=false; passiveEventBus.Clear();" not in battle:
    build_start = battle.find("private void BuildCombatants()")
    build_brace = battle.find("{", build_start)
    if build_start < 0 or build_brace < 0:
        raise SystemExit("BattleAbilityPassive: BuildCombatants reset anchor is missing")
    battle = battle[:build_brace + 1] + "\n            passiveBattleStartPublished=false; passiveEventBus.Clear();" + battle[build_brace + 1:]

write(BATTLE, battle)

# Fail closed on unsupported passive effects instead of silently consuming activations.
read_back = read(BATTLE)
for marker in (
    "public AbilityDefinition[] Abilities",
    "public PassiveDefinition[] Passives",
    "passiveEventBus.Register(unit,passive,state)",
    "PublishPassiveEvent(PassiveTrigger.BattleStart",
    "PublishPassiveEvent(PassiveTrigger.TurnStart",
    "PublishPassiveEvent(PassiveTrigger.BeforeAttack",
    "PublishPassiveEvent(PassiveTrigger.AfterAttack",
    "PublishPassiveEvent(PassiveTrigger.BeforeDamage",
    "PublishPassiveEvent(PassiveTrigger.AfterDamage",
    "PublishPassiveEvent(PassiveTrigger.AfterHeal",
    "target.IsAlly?PassiveTrigger.AllyDeath:PassiveTrigger.EnemyDeath",
    "PublishPassiveEvent(PassiveTrigger.TurnEnd",
    "BattlePassiveContext",
):
    if marker not in (read(CREATURE) + read_back):
        raise SystemExit("BattleAbilityPassive: postcondition missing " + marker)

print("Integrated configured active abilities and passive event dispatch into disposable battle runtime.")
