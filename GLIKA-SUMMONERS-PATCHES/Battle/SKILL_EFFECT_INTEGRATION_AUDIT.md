# GLIKA: SUMMONERS — Battle / skill-effect integration audit

Status: source inspection completed; runtime integration remains incomplete.

## Existing combat behavior verified in source
- Player skills are hard-coded in BattlePrototype by guardian name.
- SHIP heals the living ally with the lowest HP ratio, up to 40 HP.
- BRUM adds up to 55 shield, capped at half of MaxHp.
- IGNIS applies 3 turns of burn at 10 damage per turn after skill damage if the target survives.
- FROST applies one-turn freeze; VOLT applies one-turn stun and may chain half-power damage/control to another enemy.
- Player skill cooldown is set to 3 turns after a successful skill.
- Burn ticks on the affected unit's turn; stun/freeze skip that unit's turn.
- Bosses have a separate repeated-control resistance cooldown.
- Enemy skills include healing, shield, freeze and stun paths; bosses have their own ability execution.

## Critical integration gap
SkillDefinition defines Damage, HealLowestAlly, GrantShield, ApplyBurn, Freeze and Stun with Power, Cooldown and Duration. CreatureDefinition stores a SignatureSkill reference. The inspected BattlePrototype does not consume those references/properties; it has a separate hard-coded implementation. This is a data/runtime split and risks configured skills not matching actual combat behavior.

## Required fixes before claiming integration
1. Introduce one resolver that receives the active CreatureDefinition.SignatureSkill and applies its SkillEffect.
2. Use SkillDefinition.Power, Cooldown and Duration; do not duplicate constants in guardian-name branches.
3. Keep target rules explicit: enemy target for damage/control/burn, lowest-health living ally for heal, self/ally target for shield.
4. Preserve existing behavior during migration: SHIP heal cap, BRUM shield cap, IGNIS burn, FROST freeze, VOLT stun/chain.
5. Define stacking/refresh policy for burn, shields, freeze and stun; prevent accidental double tick or indefinite duration.
6. Ensure dead units cannot receive or tick effects; shield absorbs damage before HP; damage cannot reduce HP below zero.
7. Preserve boss control resistance and ensure resisted control does not consume an unintended extra turn.
8. Route enemy and boss abilities through compatible effect primitives without making player-only targeting assumptions.

## Runtime test matrix
- Damage: correct target, armor/element multiplier, HP clamp, death.
- HealLowestAlly: chooses lowest HP ratio among living allies, caps at missing HP; no eligible ally is a no-op.
- GrantShield: respects cap, absorbs incoming damage before HP, expires/clears at battle reset.
- ApplyBurn: applies only to survivors; exact duration and damage ticks; death mid-effect.
- Freeze/Stun: one skipped eligible turn, duration decrement once, boss resistance cooldown.
- Cooldown: starts only after successful action; decrements on the intended owner's turn; no negative values.
- Enemy and boss effects: same damage/status invariants and clear combat log.
- Battle reset/retry: no stale status, cooldown, shield or turn queue state leaks between battles.

## Exit criteria
Add Unity EditMode/PlayMode tests for every effect and at least one full battle path for each guardian. Static validator success is not a substitute for these tests.
