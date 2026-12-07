import sys

raw = int(sys.argv[1]) if len(sys.argv) == 2 else None
print(4 if raw is None else raw)
