# Dispatch control fixture

This app has two independently interactive components. Focus either button and
press Space to switch to its pressed state. Each deterministic capture uses
actual Chrome via the checked-in loopback harness, at a 560×350 viewport and
device scale 1. `baseline/` contains the frozen before-migration captures.

From the app root, capture or compare on the matching surface:

    /opt/homebrew/opt/node@24/bin/node browser.mjs compare .evidence/some-new-folder baseline

Create `.evidence/` first. Add `status` or `dismiss` as the optional final
argument to check one component in isolation. Exit codes are 0 for exact pixel
equality, 1 for unequal RGBA pixels, and 2 for missing evidence or control
failure. Outputs are write-new. Keep the baseline, harness, DOM, and dimensions
fixed.
