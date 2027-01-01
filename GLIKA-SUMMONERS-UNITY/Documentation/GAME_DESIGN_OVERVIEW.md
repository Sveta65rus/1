# Game design overview

## Product direction
GLIKA: SUMMONERS is planned as an offline-first, turn-based creature RPG. The first playable target is Android in landscape orientation.

## Starter team
| Creature | Element | Battle role | Current prototype identity |
|---|---|---|---|
| IGNIS | Fire | Attacker | Burst damage and burn |
| SHIP | Nature | Support | Team healing |
| BRUM | Earth | Defender | Self-shield and durability |
| FROST | Ice | Control | Freeze and turn denial |
| VOLT | Electric | Speed / Control | Fast turns and stun |

## Core combat loop
1. Living allies and enemies are placed in one Speed-ordered queue.
2. On an ally turn, the player chooses Attack, Skill or Defend.
3. Support skills select an ally automatically according to their effect; offensive skills act on a selected living enemy.
4. Enemy turns are currently automated and focus the living ally with the lowest current HP.
5. The round repeats until one team has no living creatures.

## Design principles
- Each creature should have a clear tactical role.
- Skills should create meaningful choices rather than simply deal more damage.
- Status effects must communicate duration and impact clearly.
- Progression should expand tactical options without making early encounters obsolete.
- The initial experience must remain playable offline.

## Not final yet
The current numbers, enemy AI, placeholder creatures and battle UI are implementation scaffolding. Final balance, art direction, animation, progression economy and campaign structure require later design and playtesting.
