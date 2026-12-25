# Combat rules — current source implementation

## Battle format and turns
- Five guardians fight the enemy line-up defined by the selected campaign stage.
- Living units enter a shared turn queue ordered by Speed, highest first.
- When the queue is empty, the next round is created.
- A player turn permits one action: Attack, Skill or Defend.
- Enemy AI prefers a low-health-ratio guardian and adds priority when it has elemental advantage.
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
- **SHIP — VERDANT RENEWAL:** restores up to 45 HP to the living ally with the lowest HP ratio. Does not require an enemy target.
- **BRUM — STONE AEGIS:** grants itself 55 shield points. Does not require an enemy target.
- **FROST — GLACIAL LOCK:** deals twice its Attack as skill power and freezes a surviving target for two skipped turns.
- **VOLT — CHAIN LIGHTNING:** deals twice its Attack to the selected/first living enemy, then half skill power to another living enemy; surviving targets can be stunned for one turn.

All guardian skills have a three-turn cooldown measured on the owner's turns. The action button displays the skill name and remaining cooldown.

## Status timing
- Burn damage is applied at the start of the affected unit's turn and decrements its remaining duration.
- Freeze and stun each skip the affected unit's turn and decrement their remaining duration.
- Status, shield and guard states are displayed in the battle HUD.
- Floating numbers show damage, healing and shield gains.

## Boss encounters
- **CINDER_ALPHA — INFERNO WAVE:** damages all living guardians and applies burn to survivors.
- **MOSSHEART_COLOSSUS — ANCIENT REGENERATION:** restores a portion of missing HP to surviving enemies.
- **MATRIX_SOVEREIGN — MATRIX PULSE:** damages all living guardians and stuns survivors.
- Bosses announce and visually telegraph their signature ability one round before it resolves; the ability then triggers on the next scheduled boss turn at the third-round cadence.

## Difficulty and visual feedback
- Enemy HP, Attack and Defense scale by 4.5% per stage number after stage 1; boss multipliers apply on top.
- Guardian level growth is 3.5% per level after level 1 to HP, Attack and Defense.
- Visual feedback includes procedural strike lunge, hit reaction, idle motion, elemental impact and floating combat numbers.
- Region themes are selected from the stage's arena ID.

## Prototype limitations
- Numerical values are implementation values, not playtest-balanced final values.
- Primitive-based models and arenas are placeholders for final authored assets.
- Boss abilities currently trigger on a round cadence; dedicated telegraphs and multi-phase behavior are not implemented.
- GitLab CI validates C# syntax and source assertions, not Unity compilation or runtime behavior.
