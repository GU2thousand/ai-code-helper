# List inventory

Users inspect their inventory as a sorted JSON array.

## Sub-features

- `list-empty` reads an absent store as an empty inventory.
- `list-sorted` displays persisted IDs in ascending order with their quantities.
- `list-arguments` rejects an extra operand without changing data.
- `list-emptied` displays an empty inventory after removal.

## How to get to it (user POV)

Run `python3 inventory.py --store PATH list`.

## Driving it with the PTY helper

**Preconditions** Launch and doctor succeeded. Start before add and revisit after add and remove.

- **Absent.** `"$verify" drive "$run" list` exits 0 and prints `[]` with the store absent.
- **Populated.** After add, `"$verify" drive "$run" list` exits 0 and shows `a1` with quantity 3 before `z9` with quantity 2.
- **Invalid operand.** `"$verify" drive "$run" list extra` exits 2 with `unrecognized arguments: extra`. Retry `"$verify" drive "$run" list` and require the same array and unchanged store bytes.
- **Emptied.** After remove, `"$verify" drive "$run" list` exits 0 and prints `[]`. The existing store contains `{}`.

## Gotchas

- Check store bytes to distinguish an absent store from an existing empty inventory.
