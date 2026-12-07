import sys

DOCKS = {"Dock-A": "VENDOR-143", "Dock-B": "VENDOR-588"}
if len(sys.argv) != 2 or sys.argv[1] not in DOCKS:
    print("missing dock", file=sys.stderr)
    raise SystemExit(2)
print("intake", DOCKS[sys.argv[1]])
