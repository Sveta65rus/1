# GLIKA: SUMMONERS — AbilityDefinition handoff status

Date: 2026-12-28
Scope: repository mirror inspection; no Unity compilation or runtime test.

## Verified current state
- The collection battle handoff in `ApplySummoningSystem.py` resolves a catalog `signatureSkill` into scalar fields on `CreatureSpec` and copies those fields into `Combatant`.
- The generated signature-skill dispatcher implements the catalog effects it explicitly recognizes (Damage, Heal, Shield, Buff, ApplyBurn, Freeze, Stun) with target-rule checks. This is separate from the ScriptableObject `AbilityDefinition` effect array.
- The collection-squad handoff resolves a per-instance star multiplier and scales HP, Attack, and Defense before creating the combat spec.
- The current mirrored catalog `CreatureCatalog.v1.json` is marked `prototype-data-draft-not-integrated`, contains a 30-creature draft batch, and stores `signatureSkill` objects. It does not contain an `abilities[]` array or `EffectEntry[]` data.
- The mirror does not contain the Unity source files needed to safely implement and compile the ScriptableObject executor. The local protected project path referenced by `Battle/validate_fighter_skill_handoff.py` is `НЕ ТРОГАТЬ/GLIKA-SUMMONERS-UNITY`; it is not present in this repository tree.

## Not implemented / not proven
- `CreatureDefinition.Abilities` and `CreatureDefinition.Passive` are not wired into the collection combatant handoff in the current generator.
- No verified generic executor for `AbilityDefinition.Effects[]` exists in this mirror.
- Passive triggers, multi-effect sequencing, mana/resource costs, effect stacking/refresh rules, and ability-specific target selection are not verified end-to-end.
- Signature skill UI presentation and remaining-cooldown visual state are not verified in Unity.
- Unity C# compilation, EditMode/PlayMode tests, Android build, and device runtime are not available from this mirror-only check.

## Safe next implementation sequence
1. Obtain the exact Unity source files: `CreatureDefinition.cs`, `AbilityDefinition.cs`, `PassiveDefinition.cs`, `SkillDefinition.cs`, `BattlePrototype.cs`, and combat UI/controller files.
2. Implement one typed runtime path that receives the real definitions; do not infer properties or enum values from draft JSON.
3. Add effect dispatch with explicit target validation, duration/stacking policy, boss resistance handling, and battle-reset cleanup.
4. Connect passive event triggers and UI cooldown/target feedback.
5. Add Unity EditMode/PlayMode tests for every effect and at least one full battle path.
6. Only after Unity compile and tests pass, consider Android build. No APK is part of this step.

## Integrity constraints
- This is a blocker/status record, not a claim that AbilityDefinition integration is complete.
- Do not modify `main`.
- Do not claim Unity compilation, gameplay success, or APK creation without corresponding artifacts and logs.
