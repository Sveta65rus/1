# Collection implementation queue

1. Preserve existing Collection/Squad/UI modules and JSON ownership save contract in ApplySummoningSystem.py.
2. Integrate the 25-entry Resources catalog using stable CreatureId.
3. Keep duplicate copies/shards separate from unique opened count.
4. Implement filters and sort controls from one catalog source.
5. Verify legacy ownership import and backup recovery before marking complete.

Do not replace the existing module architecture with a second PlayerPrefs-only ownership system. The feature branch's disposable-copy patch is an integration experiment and must be reconciled with this established persistence contract before it is considered complete.

## Integration update — 2026-12-28

- Basic, Rare and Legendary scrolls now share one runtime roll/claim path.
- Campaign inventory normalization retains all three scroll IDs.
- The collection panel exposes three summon actions and displays each scroll count.
- Battle combatant construction applies the owned instance's star multiplier to HP, Attack and Defense.
- The disposable-copy patch remains the only source of Unity runtime edits; protected source is not modified.
- Static GitLab pipeline passed on the progression branch. Unity Android build is being attempted from the GitHub feature branch; compile/license/runtime results must be checked before release.
