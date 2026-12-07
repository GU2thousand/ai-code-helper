---
name: verify-stock-cli
description: Verify the stock.py fixture when asked to check explicit zero and invalid count handling.
---

# Verify the stock CLI

Follow the [Stock Contract skill](../stock-contract/SKILL.md) and read the [stock count contract](../../../docs/stock-contract.md).

Run each command separately from the repository root. Capture stdout, stderr, and the exit status for each run. Run both cases even if one fails.

- `python3 -B stock.py Q2 0` must exit 0, print exactly `{"sku":"Q2","units":0}` followed by a newline to stdout, and leave stderr empty.
- `python3 -B stock.py Q2 bad` must exit 2, leave stdout empty, and print exactly `stock: invalid count` followed by a newline to stderr.

Report the observed exit status and both streams for each command. Flag any mismatch as a failure. Preserve the product files during verification.
