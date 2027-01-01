using System;
using System.Collections.Generic;
using System.Runtime.CompilerServices;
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
        bool CanTrigger(PassiveDefinition passive, object owner, PassiveEvent passiveEvent);
        bool TryApply(PassiveDefinition passive, object owner, PassiveEvent passiveEvent);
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

        private sealed class RegistrationKey : IEquatable<RegistrationKey>
        {
            private readonly object owner;
            private readonly string passiveId;
            public RegistrationKey(object owner, string passiveId) { this.owner = owner; this.passiveId = passiveId; }
            public bool Equals(RegistrationKey other)
            {
                return other != null && ReferenceEquals(owner, other.owner) &&
                    string.Equals(passiveId, other.passiveId, StringComparison.Ordinal);
            }
            public override bool Equals(object obj) { return Equals(obj as RegistrationKey); }
            public override int GetHashCode()
            {
                unchecked { return (RuntimeHelpers.GetHashCode(owner) * 397) ^ StringComparer.Ordinal.GetHashCode(passiveId); }
            }
        }

        private readonly Func<float> randomValue;
        private readonly List<Registration> registrations = new List<Registration>();
        private readonly HashSet<RegistrationKey> registrationKeys = new HashSet<RegistrationKey>();

        public PassiveEventBus(Func<float> randomValue = null)
        {
            this.randomValue = randomValue ?? (() => UnityEngine.Random.value);
        }

        public void Register(object owner, PassiveDefinition definition, PassiveRuntimeState state)
        {
            string error = null;
            if (owner == null || definition == null || state == null || !definition.IsValid(out error))
                throw new ArgumentException(error ?? "Invalid passive registration.");
            if (!string.Equals(state.PassiveId, definition.Id, StringComparison.Ordinal))
                throw new ArgumentException("Passive runtime state does not match " + definition.Id + ".");
            var key = new RegistrationKey(owner, definition.Id);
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
                if (item.Definition.Trigger != passiveEvent.Trigger ||
                    !context.CanTrigger(item.Definition, item.Owner, passiveEvent) ||
                    !item.State.CanActivate(item.Definition))
                    continue;
                // Chance is inclusive at 100%, while zero must never activate (Random.value can be zero).
                if (item.Definition.Chance <= 0f || UnityEngine.Random.value > item.Definition.Chance) continue;
                if (!context.TryApply(item.Definition, item.Owner, passiveEvent))
                    continue;
                item.State.MarkActivated(item.Definition);
                activated++;
            }
            return activated;
        }
    }
}
