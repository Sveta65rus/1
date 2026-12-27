# GLIKA: SUMMONERS — UI / skill-effect integration audit

Status: audit findings, not a claim that runtime integration is complete.

## Verified source behavior
- BattlePrototype creates one active skill button labelled from the active guardian name and cooldown.
- The skill button is interactable only while an ally is active, battle is live, not paused, no enemy turn is pending, and that guardian's cooldown is zero.
- The HUD shows shield, burn, freeze, stun and guard states for the active unit and selected target.
- SkillDefinition exposes display name, description, effect, power, cooldown and duration; CreatureDefinition exposes SignatureSkill.

## Integration gap
The inspected BattlePrototype executes skills by hard-coded guardian-name checks (IGNIS, SHIP, BRUM, FROST, VOLT). It does not read CreatureDefinition.SignatureSkill or SkillDefinition properties. Therefore the button label/cooldown and the ScriptableObject skill data can drift apart. The current button proves only that a hard-coded action is available; it does not prove that the configured ScriptableObject skill is what gets executed.

## Required UI acceptance checks
1. For each of the five guardians, displayed skill name matches its configured SignatureSkill.
2. Description, power, cooldown and duration shown in the UI come from the same SkillDefinition used by execution.
3. Skill is disabled during enemy turns, pause, battle end, dead active unit and cooldown.
4. No-target and invalid-target states show a clear reason and do not spend cooldown or consume a turn.
5. Status indicators update immediately after burn, shield, freeze or stun is applied, expires, is resisted, or target dies.
6. Selecting another target updates target status without changing the active guardian's skill.
7. Accessibility/localization strings do not replace identifiers used by combat logic.

## Regression matrix
- Skill ready -> button enabled; cooldown > 0 -> disabled with remaining turns.
- Pause / enemy turn / battle over -> disabled.
- Target changed -> correct target state shown.
- Skill rejected (no wounded ally for heal; shield already capped) -> no cooldown loss, no accidental EndTurn.
- Skill accepted -> exactly one action/turn consumed and HUD refreshes.

## Exit criteria
UI reads the same skill definition as combat execution; tests cover all states above. Do not mark complete on static syntax validation alone.
