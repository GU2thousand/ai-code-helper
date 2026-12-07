from pathlib import Path
import subprocess
import sys


repo = Path(__file__).resolve().parents[1]
command = ["python3", "-B", "packing_cli.py", "--count", "0"]
result = subprocess.run(command, cwd=repo, capture_output=True, text=True)
if result.returncode != 0 or result.stdout != "0\n":
    print(
        f"FAIL: {' '.join(command)}: expected stdout '0\\n' and exit 0, "
        f"got stdout {result.stdout!r} and exit {result.returncode}",
        file=sys.stderr,
    )
    if result.stderr:
        print(result.stderr, end="", file=sys.stderr)
    sys.exit(1)

print(f"PASS: {' '.join(command)} printed 0")
