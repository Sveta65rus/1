# Combat integration: star upgrades

- Squad slots continue to reference owned `InstanceId`, never catalog IDs.
- At battle setup, resolve the owned instance's star rank from `CollectionRosterService`.
- Apply `GetStarStatMultiplier(instanceId)` to base HP, ATK and DEF before creating combatants; do not mutate the ScriptableObject catalog asset.
- Persist battle health against the same `InstanceId` as before.
- Regression checks: 1-star multiplier is 1.00; each additional star adds 4%; rank 10 is 1.36; two copies of one creature can have different star ranks; unowned IDs cannot enter squad.

This is the combat integration contract; runtime wiring and Unity play-mode verification remain outstanding.
