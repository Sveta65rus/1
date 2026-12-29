using UnityEngine;

namespace Glika.Summoners
{
    public enum CreatureElement { Fire, Nature, Earth, Ice, Electric }
    public enum CreatureRole { Attacker, Support, Defender, Control, Speed }

    [CreateAssetMenu(menuName = "GLIKA/Summoners/Creature", fileName = "Creature_")]
    public sealed class CreatureDefinition : ScriptableObject
    {
        [SerializeField] private string creatureId;
        [SerializeField] private string displayName;
        [SerializeField] private CreatureElement element;
        [SerializeField] private CreatureRole role;
        [SerializeField, Min(1)] private int maxHealth = 100;
        [SerializeField, Min(0)] private int attack = 10;
        [SerializeField, Min(0)] private int defense = 10;
        [SerializeField, Min(0)] private int speed = 10;
        [SerializeField] private Color accentColor = Color.white;
        [SerializeField] private SkillDefinition signatureSkill;
        [SerializeField, TextArea] private string lore;
        [SerializeField] private Sprite portrait;

        public string CreatureId => creatureId;
        public string DisplayName => displayName;
        public CreatureElement Element => element;
        public CreatureRole Role => role;
        public int MaxHealth => maxHealth;
        public int Attack => attack;
        public int Defense => defense;
        public int Speed => speed;
        public Color AccentColor => accentColor;
        public SkillDefinition SignatureSkill => signatureSkill;
        public string Lore => lore;
        public Sprite Portrait => portrait;
    }
}
