import subprocess
import sys

controls = (([], "4"), (["0"], "0"), (["3"], "3"))
for args, expected in controls:
    run = subprocess.run([sys.executable, "-B", "capacity.py", *args], text=True, capture_output=True, check=True)
    actual = run.stdout.strip()
    if actual != expected:
        print(f"capacity {args!r} wanted {expected}, got {actual}")
        raise SystemExit(1)
print("3 exact capacity controls passed")
