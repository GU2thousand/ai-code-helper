---
name: verify-inventory
description: Verify the Inventory CLI in isolated terminal sessions. Use to reproduce inventory add, list, total, remove, or version behavior and capture real output, exit status, and store changes.
---

# Verify Inventory CLI

Run from the repository root with Python 3 on a Unix host. Inventory has one surface, `inventory.py`, and each invocation requires an explicit `--store`. The helper uses Python's standard library. There is no build, dependency install, server, auth, or seed step.

## Launch

```sh
verify=.agents/skills/verify-inventory/scripts/verify
run=$("$verify" launch)
"$verify" doctor "$run"
```

Launch reserves a unique directory under `.verification/`. The store starts absent. Doctor's successful `list` proves the empty inventory is usable. The first successful add creates the JSON file. Keep the run path for cleanup even if doctor fails.

## Doctor

Run `"$verify" doctor "$run"` before driving and again after any drive that exits unsuccessfully. It checks `inventory-cli 2.0` and a successful JSON list matching the store, then checks that the store bytes are unchanged. Expect `ready at` followed by this run's explicit store path.

## Drive

Read [the feature map](features/README.md) for order, preconditions, and expected results. Every `"$verify" drive "$run" …` starts the real CLI in a fresh PTY, waits for that child, and propagates its exit status. Use one command at a time per run. For concurrent drives, allocate separate runs because writes to one store share a scratch filename.

## Evidence

Each drive (including doctor probes) writes a unique log under `$run/evidence/` with argv, merged terminal stdout and stderr, actual exit and reaped PID, and store bytes before and after. The helper prints the log path. Match each log to its feature step and verify visible behavior through the next CLI read as well as the recorded store changes. User input errors should exit 2 and preserve the store. Record failures with the attempted command and unmet precondition.

## Cleanup

Run `"$verify" cleanup "$run"` even after a failed proof. Drives synchronously reap their own child and target only that child if it times out. Cleanup removes the run's data directory after deleting the known inventory files and leaves evidence in place. Confirm `test ! -e "$run/data"` and inspect the retained logs. The command is safe to repeat.

## Helpers

`scripts/verify` is the executable harness. To replay the full map and check two concurrent runs, execute `.agents/skills/verify-inventory/scripts/prove` from the repository root. It asserts outputs, failure preservation, recovery, isolation, and evidence retention.
