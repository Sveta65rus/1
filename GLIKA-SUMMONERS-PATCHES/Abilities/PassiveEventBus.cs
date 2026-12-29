using System;
using System.Collections.Generic;
using UnityEngine;

namespace Glika.Summoners
{
    public sealed class PassiveEvent
    {
        public PassiveTrigger Trigger;
        public object Source;
        public object Target;
        public float Magnitude;
    }

    public interface IPassiveExecutionContext
    {
        bool TryApply(PassiveDefinition passive, object owner, object eventTarget, float magnitude);
        void Log(string message);
    }

    public sealed class PassiveRuntimeState
    {
        public string PassiveId { get; private set; }
        public int CooldownRemaining { get; private set; }
        public int Activations { get; private set; }

        public PassiveRuntimeState(string passiveId) { PassiveId = passiveId; }
        public void TickTurn() { if (CooldownRemaining > 0) CooldownRemaining--; }
        public bool CanActivate(PassiveDefinition definition)
        {
            return definition != null && CooldownRemaining == 0 &&
                (definition.MaxActivationsPerBattle <= 0 || Activations < definition.MaxActivationsPerBattle);
        }
        public void MarkActivated(PassiveDefinition definition)
        {
            Activations++;
            CooldownRemaining = Mathf.Max(0, definition.InternalCooldownTurns);
        }
    }

    public sealed class PassiveEventBus
    {
        private sealed class Registration
        {
            public object Owner;
            public PassiveDefinition Definition;
            public PassiveRuntimeState State;
        }

        private readonly List<Registration> registrations = new List<Registration>();
        private readonly HashSet<string> registrationKeys = new HashSet<string>();

        public void Register(object owner, PassiveDefinition definition, PassiveRuntimeState state)
        {
            string error = null;
            if (owner == null || definition == null || state == null ||
                definition == null || !definition.IsValid(out error))
                throw new ArgumentException(error ?? "Invalid passive registration.");
            string key = owner.GetHashCode() + ":" + definition.Id;
            if (!registrationKeys.Add(key)) return;
            registrations.Add(new Registration { Owner = owner, Definition = definition, State = state });
        }

        public void Clear()
        {
            registrations.Clear();
            registrationKeys.Clear();
        }

        public int Publish(PassiveEvent passiveEvent, IPassiveExecutionContext context)
        {
            if (passiveEvent == null || context == null) return 0;
            int activated = 0;
            // Snapshot protects iteration if an effect removes or adds registrations.
            Registration[] snapshot = registrations.ToArray();
            foreach (Registration item in snapshot)
            {
                if (item.Definition.Trigger != passiveEvent.Trigger || !item.State.CanActivate(item.Definition))
                    continue;
                if (UnityEngine.Random.value > item.Definition.Chance) continue;
                if (!context.TryApply(item.Definition, item.Owner, passiveEvent.Target, passiveEvent.Magnitude))
                    continue;
                item.State.MarkActivated(item.Definition);
                activated++;
            }
            return activated;
        }
    }
}
