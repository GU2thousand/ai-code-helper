# Add inventory

Users save a new ID with a positive integer quantity.

## Sub-features

- `add-first` creates the store and persists the first item.
- `add-duplicate` rejects reuse of an existing ID.
- `add-quantity` rejects zero and rejects noninteger input.
- `add-retry` saves a new ID after a failed operation.

## How to get to it (user POV)

Run `python3 inventory.py --store PATH add ID QUANTITY`.

## Driving it with the PTY helper

**Preconditions** The main run has shown an empty list and the store is absent.

- **Create.** `"$verify" drive "$run" add z9 2` exits 0 with `{"status":"add","id":"z9"}`. `"$verify" drive "$run" list` shows only `z9` with quantity 2.
- **Duplicate.** `"$verify" drive "$run" add z9 8` exits 2 with `duplicate item`.
- **Invalid quantities.** `"$verify" drive "$run" add a1 0` and `"$verify" drive "$run" add a1 nope` exit 2 with `quantity must be positive` and `invalid int value`, respectively.
- **Recover.** Confirm all three errors preserved identical store bytes. `"$verify" drive "$run" add a1 3` exits 0 with `{"status":"add","id":"a1"}`. Continue with the populated list.

## Gotchas

- The add status reports the ID. Verify quantity through list and stored bytes.
