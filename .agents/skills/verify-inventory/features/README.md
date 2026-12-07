# Inventory verification map

Run launch and doctor in [the skill](../SKILL.md) first. The main journey starts with an absent store and proceeds through version, empty list and total, add, populated list and total, remove, and empty list and total again. The fixtures are `z9` and `a1`.

- [Version](version.md) checks the installed CLI version and argument handling.
- [List](list.md) covers absent, populated, sorted, and emptied stores.
- [Add](add.md) covers first creation, persistence, duplicate and quantity errors, and recovery.
- [Total](total.md) checks quantities summed across absent, populated, and emptied stores.
- [Remove](remove.md) covers unknown IDs, deleting one of two items, and deleting the last item.

Use the version and empty-list steps before add. Use the populated-list steps after add and the emptied-list step after remove. The [proof helper](../scripts/prove) runs that full sequence and drives a second store concurrently. Match each command's log to the feature and retain all logs through cleanup. Report failed preconditions at the affected step.
