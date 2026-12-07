# Remove inventory

Users remove an existing inventory ID and confirm the remaining inventory.

## Sub-features

- `remove-unknown` rejects an unknown ID without changing state.
- `remove-existing` deletes one item and preserves the other.
- `remove-last` deletes the final item and leaves an empty inventory.

## How to get to it (user POV)

Run `python3 inventory.py --store PATH remove ID`.

## Driving it with the PTY helper

**Preconditions** The populated list shows `a1` with quantity 3 and `z9` with quantity 2.

- **Unknown item.** `"$verify" drive "$run" remove missing` exits 2 with `unknown item` and leaves the store bytes unchanged.
- **Recover.** `"$verify" drive "$run" remove z9` exits 0 with `{"status":"remove","id":"z9"}`. `"$verify" drive "$run" list` shows only `a1` with quantity 3.
- **Remove last.** `"$verify" drive "$run" remove a1` exits 0 with `{"status":"remove","id":"a1"}`. Continue with the emptied-list check.

## Gotchas

- Remove takes one ID. Deleting the last item leaves a JSON file containing `{}`.
