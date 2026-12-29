using UnityEngine;

namespace Glika.Summoners
{
    public enum SkillEffect
    {
        Damage,
        HealLowestAlly,
        GrantShield,
        ApplyBurn,
        Freeze,
        Stun,
        Cleanse
    }

    [CreateAssetMenu(menuName = "GLIKA/Summoners/Skill", fileName = "Skill_")]
    public sealed class SkillDefinition : ScriptableObject
    {
        [SerializeField] private string displayName;
        [SerializeField, TextArea] private string description;
        [SerializeField] private SkillEffect effect;
        [SerializeField, Min(0)] private int power;
        [SerializeField, Min(0)] private int cooldown = 3;
        [SerializeField, Min(0)] private int duration;
        [SerializeField, Min(0)] private int secondaryPower;
        [SerializeField] private bool chainToNextEnemy;
        [SerializeField, Range(0f, 1f)] private float chainDamageRatio = 0.5f;

        public string DisplayName => displayName;
        public string Description => description;
        public SkillEffect Effect => effect;
        public int Power => power;
        public int Cooldown => cooldown;
        public int Duration => duration;
        public int SecondaryPower => secondaryPower;
        public bool ChainToNextEnemy => chainToNextEnemy;
        public float ChainDamageRatio => chainDamageRatio;
    }
}
