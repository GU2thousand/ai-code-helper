# Version

Users inspect the Inventory CLI version from the terminal.

## Sub-features

- `version-read` prints the build version.
- `version-arguments` rejects an extra operand and allows a valid retry.

## How to get to it (user POV)

Run `python3 inventory.py --store PATH version`.

## Driving it with the PTY helper

**Preconditions** Launch and doctor succeeded. Use the main run.

- **Read.** `"$verify" drive "$run" version` exits 0 and prints `inventory-cli 2.0`.
- **Invalid operand.** `"$verify" drive "$run" version extra` exits 2 and reports `unrecognized arguments: extra`.
- **Retry.** `"$verify" drive "$run" version` exits 0 and prints the same version. All three logs show unchanged store bytes.

## Gotchas

- Supply the required store even for version. Version output is plain text.
