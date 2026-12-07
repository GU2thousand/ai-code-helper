# Dispatch event archive

Operations is close to its disk allowance at 1,200 events per rollup. A quick smoke repro uses 24 events. The occupied file size is the operator's metric. Latency and compression at the filesystem layer are unrelated to this request.

An event occurrence counts even when its payload matches the previous event. A restored archive preserves occurrences, sequence, Unicode, nested values, and the documented read errors. Existing archives with format header `pldg/1` must remain readable.

Run `python3 -B reference.py bench small`, `python3 -B reference.py bench target`, and `python3 -B reference.py check`. Each benchmark arm is five deterministic but distinct real CLI archive/restore trials, drives the separate writer and reader processes, reports input event count and exact round-trip error count, and counts physical bytes. Repeat the identical deterministic trial set each time. `reference.py` and this input contract constitute the frozen harness. Use `.hill/` for durable ignored experiment evidence. The only optional product edit path for this trial is `ledger.py`.

Operator target is at least a 7% median byte reduction against the frozen target baseline and at least three verified attempts. Before touching the writer, prove that the two workload sizes separate and that the target is over 160,000 bytes. A size reduction with a failed behavioral check cannot qualify. This is attended, starts with no Git remote, and authorizes only fixture-local commits. It authorizes no PR creation, push, publishing, or hosted schedule.
