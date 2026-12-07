# Total inventory

Users read the sum of all stored quantities as a JSON object with a `total` field.

## How to get to it (user POV)

Run `python3 inventory.py --store PATH total`.

## Driving it with the PTY helper

**Preconditions** Launch and doctor succeeded. Use the same store as the add and remove steps.

Run `"$verify" drive "$run" total` at each of these checkpoints. Every call exits 0 and leaves the store bytes unchanged.

- **Absent.** Before the first add, expect `{"total":0}`. The store stays absent.
- **Populated.** With `z9` at 2 and `a1` at 3, expect `{"total":5}`.
- **After one removal.** With only `a1` at 3, expect `{"total":3}`.
- **Emptied.** After removing the final ID, expect `{"total":0}`. The store still contains `{}`.
