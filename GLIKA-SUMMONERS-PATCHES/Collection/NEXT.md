# Collection implementation queue

1. Preserve existing Collection/Squad/UI modules and JSON ownership save contract in ApplySummoningSystem.py.
2. Integrate the 25-entry Resources catalog using stable CreatureId.
3. Keep duplicate copies/shards separate from unique opened count.
4. Implement filters and sort controls from one catalog source.
5. Verify legacy ownership import and backup recovery before marking complete.

Do not replace the existing module architecture with a second PlayerPrefs-only ownership system. The feature branch's disposable-copy patch is an integration experiment and must be reconciled with this established persistence contract before it is considered complete.