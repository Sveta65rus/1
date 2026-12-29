using System;
using System.Collections.Generic;
using UnityEngine;

namespace Glika.Summoners
{
    public sealed class AbilityRuntimeState
    {
        public string AbilityId { get; private set; }
        public int CooldownRemaining { get; private set; }
        public int Activations { get; private set; }

        public AbilityRuntimeState(string abilityId) { AbilityId = abilityId; }
        public void StartCooldown(int turns) { CooldownRemaining = Mathf.Max(0, turns); }
        public void TickTurn() { if (CooldownRemaining > 0) CooldownRemaining--; }
        public void MarkActivated() { Activations++; }
    }

    public sealed class AbilityExecutionRequest
    {
        public AbilityDefinition Definition;
        public object Caster;
        public object SelectedTarget;
        public IList<object> Allies;
        public IList<object> Enemies;
        public AbilityRuntimeState RuntimeState;
    }

    public interface IAbilityExecutionContext
    {
        bool TryReserve(AbilityResource resource, int amount, out object reservation);
        void CommitReservation(object reservation);
        void CancelReservation(object reservation);
        bool TryResolveTargets(AbilityTargetRule rule, object caster, object selectedTarget,
            IList<object> allies, IList<object> enemies, int maxTargets, out IList<object> targets);
        bool TryApply(AbilityEffect effect, object caster, object target, float power,
            float secondaryPower, int durationTurns);
        void Log(string message);
    }

    public static class AbilityExecutor
    {
        public static bool TryExecute(AbilityExecutionRequest request, IAbilityExecutionContext context)
        {
            if (request == null || context == null || request.Definition == null ||
                request.RuntimeState == null) return false;

            AbilityDefinition ability = request.Definition;
            string validationError = null;
            if (ability.Kind != AbilityKind.Active || !ability.IsValid(out validationError))
            {
                context.Log(validationError ?? "Only valid active abilities can be manually executed.");
                return false;
            }
            if (request.RuntimeState.CooldownRemaining > 0)
            {
                context.Log(ability.DisplayName + ": cooldown " + request.RuntimeState.CooldownRemaining + ".");
                return false;
            }
            if (!context.TryResolveTargets(ability.TargetRule, request.Caster, request.SelectedTarget,
                    request.Allies, request.Enemies, ability.MaxTargets, out IList<object> targets) ||
                targets == null || targets.Count == 0)
            {
                context.Log(ability.DisplayName + ": no valid target.");
                return false;
            }

            if (!context.TryReserve(ability.Resource, ability.ResourceCost, out object reservation))
            {
                context.Log(ability.DisplayName + ": insufficient resource.");
                return false;
            }

            var applied = new List<object>();
            foreach (object target in targets)
            {
                if (target == null) continue;
                if (context.TryApply(ability.Effect, request.Caster, target, ability.Power,
                        ability.SecondaryPower, ability.DurationTurns))
                    applied.Add(target);
            }
            if (applied.Count == 0)
            {
                context.CancelReservation(reservation);
                context.Log(ability.DisplayName + ": effect could not be applied.");
                return false;
            }
            context.CommitReservation(reservation);

            request.RuntimeState.MarkActivated();
            request.RuntimeState.StartCooldown(ability.CooldownTurns);
            if (ability.ChainToNextTarget && applied.Count > 1)
            {
                for (int i = 1; i < applied.Count; i++)
                    context.TryApply(AbilityEffect.Damage, request.Caster, applied[i],
                        ability.Power * ability.ChainPowerRatio, 0f, 0);
            }
            return true;
        }
    }
}
