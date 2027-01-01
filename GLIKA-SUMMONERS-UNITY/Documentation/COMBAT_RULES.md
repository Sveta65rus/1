# Combat rules — current source implementation

## Battle format and turns
- Five guardians fight the enemy line-up defined by the selected campaign stage.
- Living units enter a shared turn queue ordered by Speed, highest first.
- When the queue is empty, the next round is created.
- A player turn permits one action: Attack, Skill or Defend.
- Enemy AI uses distinct roles: CINDER pressures vulnerable targets, MOSS heals a wounded enemy, BASALT builds a capped shield, GLACIER freezes a target and SPARK stuns a target. Support and control actions have individual cooldowns.
- Defeated units no longer receive turns. Battle ends when either side has no living units.

## Damage, defence and affinity
- Raw damage is at least one point after Defense is subtracted.
- Defend halves incoming damage for the current round; defending flags reset at the start of a new round.
- Shield points absorb damage before HP.
- Elemental cycle: **FIRE > NATURE > EARTH > ELECTRIC > ICE > FIRE**.
- A strong matchup multiplies attack power by 1.35; a resisted matchup multiplies it by 0.85; other matchups are neutral.
- The battle log reports elemental advantage and resistance.

## Guardian signature skills
- **IGNIS — INFERNO CLAW:** deals twice its Attack as skill power and applies 10 burn damage for three affected turns if the target survives.
- **SHIP — VERDANT RENEWAL:** restores up to 40 HP to the living ally with the lowest HP ratio. It cannot be used when every living ally is at full health and does not require an enemy target.
- **BRUM — STONE AEGIS:** adds up to 55 shield points, with total shield capped at 50% of BRUM's maximum HP. It cannot be used when the shield is already full.
- **FROST — GLACIAL LOCK:** deals twice its Attack as skill power and freezes a surviving target for one skipped turn.
- **VOLT — CHAIN LIGHTNING:** deals twice its Attack to the selected/first living enemy, then half skill power to another living enemy; surviving targets can be stunned for one turn.
- Bosses resist repeated control: after a successful freeze or stun, a boss cannot be controlled again until its next boss turn has passed.

All guardian skills have a three-turn cooldown measured on the owner's turns. The action button displays the skill name and remaining cooldown.

## Status timing
- Burn damage is applied at the start of the affected unit's turn and decrements its remaining duration.
- Freeze and stun each skip the affected unit's turn and decrement their remaining duration.
- Status, shield and guard states are displayed in the battle HUD.
- Floating numbers show damage, healing and shield gains.

## ScriptableObject signature skills

The five starter fighters use their assigned `CreatureDefinition.SignatureSkill` at runtime when the complete starter asset set is available. The runtime dispatcher reads each skill's configured power, cooldown and duration; no-op healing or shield actions do not consume the turn or cooldown.

- **IGNIS — Flame Burst:** 48 initial skill power, then 3 burn ticks of 10 damage when the target survives.
- **SHIP — Verdant Renewal:** restores up to 40 HP to the living ally with the lowest HP ratio; never exceeds missing HP.
- **BRUM — Stone Aegis:** adds up to 55 shield to self or a selected living ally, capped at 50% of target max HP.
- **FROST — Absolute Zero:** 38 initial skill power and one-turn freeze if the target survives.
- **VOLT — Overload:** 42 initial skill power and one-turn stun; then chains half power and stun to a second surviving enemy when available.

Ally selection is accepted for support targets. A normal attack always resolves against an enemy, even if an ally was selected. Boss repeated-control resistance remains authoritative.

## Boss encounters
- **CINDER_ALPHA — INFERNO WAVE:** damages all living guardians and applies burn to survivors. Damage increases in phase two.
- **MOSSHEART_COLOSSUS — ANCIENT REGENERATION:** restores a portion of missing HP to surviving enemies; the restored fraction increases in phase two.
- **MATRIX_SOVEREIGN — MATRIX PULSE:** damages all living guardians and stuns survivors. Damage increases in phase two.
- Every boss enters phase two at or below 50% HP, gains 15% Attack and announces the phase transition.
- Bosses announce and visually telegraph their signature ability one round before it resolves; the ability then triggers on the next scheduled boss turn at the third-round cadence.

## Difficulty and visual feedback
- Enemy HP, Attack and Defense use a rising stage curve: `1 + 0.04 × (stage − 1) + 0.0008 × (stage − 1)²`; boss multipliers apply on top.
- Guardian level growth is 3.5% per level after level 1 to HP, Attack and Defense.
- Visual feedback includes procedural strike lunge, hit reaction, idle motion, elemental impact and floating combat numbers.
- Region themes are selected from the stage's arena ID.

## Prototype limitations
- Numerical values are implementation values, not playtest-balanced final values.
- Primitive-based models and arenas are placeholders for final authored assets.
- Boss abilities use a telegraphed round cadence and a 50%-HP second phase; dedicated boss-specific phase models and authored animations remain future work.
- GitHub Actions performs static project validation and C# syntax parsing, then attempts a Unity Android build; only a successful Unity build confirms compilation.
