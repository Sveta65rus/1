# GLIKA: SUMMONERS — AbilityDefinition handoff status

Date: 2026-12-28
Scope: repository mirror inspection; no Unity compilation or runtime test.

## Verified current state
- The collection battle handoff in `ApplySummoningSystem.py` resolves a catalog `signatureSkill` into scalar fields on `CreatureSpec` and copies those fields into `Combatant`.
- The generated signature-skill dispatcher implements the catalog effects it explicitly recognizes (Damage, Heal, Shield, Buff, ApplyBurn, Freeze, Stun) with target-rule checks. This is separate from the ScriptableObject `AbilityDefinition` effect array.
- The collection-squad handoff resolves a per-instance star multiplier and scales HP, Attack, and Defense before creating the combat spec.
- The current mirrored catalog `CreatureCatalog.v1.json` is marked `prototype-data-draft-not-integrated`, contains a 30-creature draft batch, and stores `signatureSkill` objects. It does not contain an `abilities[]` array or `EffectEntry[]` data.
- The protected Unity reference source is present in this mirror under `НЕ ТРОГАТЬ/GLIKA-SUMMONERS-UNITY/`. It must remain read-only; implementation changes are applied to a disposable CI copy through patch scripts. The source currently includes `CreatureDefinition.cs`, `SkillDefinition.cs`, `BattlePrototype.cs`, and `CampaignProgress.cs`.

## Not implemented / not proven
- The patch library contains `Abilities/AbilityContract.cs`, `Abilities/AbilityRuntime.cs`, and `Abilities/PassiveEventBus.cs`; `ApplyAbilitySystem.py` installs these into the disposable Unity copy. `AbilityDefinition` and `AbilityExecutor` are declared in those files (not as separate `AbilityDefinition.cs` / `AbilityExecutor.cs` files).
- `AbilityDefinition` currently maps a legacy `signatureSkill` into one typed effect. It is not a general `Effects[]` sequencer, and `CreatureDefinition.cs` still has no serialized `Abilities[]` or passive list.
- The collection roster generator now attempts to resolve `CreatureDefinition` by `CreatureId` and pass it to `CreatureSpec`; this is conditional on a matching ScriptableObject being present in `Resources/GLIKA/Creatures`.
- Passive triggers, multi-effect sequencing, mana/resource costs, effect stacking/refresh rules, and ability-specific target selection are not verified end-to-end.
- Signature skill UI presentation and remaining-cooldown visual state are not verified in Unity.
- Unity C# compilation, EditMode/PlayMode tests, Android build, and device runtime are not available from this mirror-only check.

## Safe next implementation sequence
1. Extend the actual `CreatureDefinition.cs` data model and catalog schema only after defining a backward-compatible migration.
2. Decide whether to retain the current single-effect legacy adapter or introduce a true ordered `Effects[]` contract; do not describe the former as the latter.
3. Connect passive definitions to battle lifecycle events and enforce trigger, chance, cooldown, and activation limits.
4. Replace direct base-stat mutation with reversible, independently tracked modifiers; define stacking, refresh, cleanse, death, and turn-duration rules.
5. Repair collection save compatibility so summoned `GLK-*` IDs are not discarded by the starter-only whitelist; test old save versions before changing the schema.
6. Add EditMode/PlayMode tests for every supported effect and at least one full battle path. Only after Unity compile and tests pass, consider Android build.

## Integrity constraints
- This is a blocker/status record, not a claim that AbilityDefinition integration is complete.
- Do not modify `main`.
- Do not claim Unity compilation, gameplay success, or APK creation without corresponding artifacts and logs.


## 2026-12-28 — Increment 1 prepared from supplied Scripts.rar
- The user supplied the Unity Scripts archive. Source inspection confirmed the data handoff gap: RosterController created CreatureSpec without passing CreatureDefinition, so Abilities/Passive/SignatureSkill were lost before combatant creation.
- Prepared source patch archive GLIKA_SUMMONERS_AbilityDefinition_Increment1.zip. It updates RosterController.cs and BattlePrototype.cs, and adds Battle/validate_ability_handoff.py plus Battle/ABILITY_DEFINITION_INCREMENT_1.md.
- Active AbilityDefinition wiring passes CreatureDefinition to CreatureSpec and Combatant; first configured Active ability is routed through an EffectEntry executor for Damage, Heal, Shield, Buff, Debuff and Cleanse; target types are resolved; ally click targeting is added; timed stat modifiers tick on owner turns; UI shows configured ability name and cooldown.
- Fail-closed limitations: Summon effect, nonzero mana cost, unsupported stat modifiers and invalid effect arrays are rejected. PassiveDefinition is carried but not executed because EffectEntry has no trigger/event contract. Only the first active ability is selected; multi-ability UI is not implemented. Legacy SkillDefinition/name-based path remains fallback.
- Static audit: 17/17 checks passed; C# delimiter scan passed. These are source/static checks only. No Unity compiler, EditMode/PlayMode tests, Android build, or device test was run.
- The separate `GLIKA_SUMMONERS_AbilityDefinition_Increment1.zip` remains a local patch archive and is not the same implementation as the legacy-signature AbilityRuntime in `GLIKA-SUMMONERS-PATCHES/Abilities/`. Do not claim that its multi-effect `Effects[]` executor has been merged. No APK built; main untouched.
