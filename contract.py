import argparse
import itertools
import json
from pathlib import Path
import subprocess
import sys


CHANNELS = ("email", "sms")
INITIALIZED = (None, False, True, 1, "true")
MODES = (None, "pause", "urgent", "automatic", "unrecognized", 0, [], {})


def capture(root):
    cases = [(channel, json.dumps({"initialized": flag, "mode": mode}))
             for channel, flag, mode in itertools.product(CHANNELS, INITIALIZED, MODES)]
    cases.extend((channel, payload) for channel in CHANNELS for payload in
                 ("{}", "{\"mode\":\"urgent\"}", "{\"initialized\":true}", "{", "", "null", "42"))
    cases.extend((("ping", "{not valid"), ("invalid", "{}")))
    records = []
    for channel, payload in cases:
        result = subprocess.run([sys.executable, "-B", str(root / "app.py"), channel],
                                input=payload, text=True, capture_output=True, timeout=5)
        records.append({"channel": channel, "input": payload, "exit": result.returncode,
                        "stdout": result.stdout, "stderr": result.stderr})
    return records


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("capture", "check"))
    parser.add_argument("snapshot", type=Path)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parent)
    args = parser.parse_args()
    records = capture(args.root.resolve())
    if args.action == "capture":
        with args.snapshot.open("x") as stream:
            json.dump(records, stream, indent=2)
        print(f"captured {len(records)} public CLI cases")
        return 0
    expected = json.loads(args.snapshot.read_text())
    if len(records) != len(expected):
        raise SystemExit("case count changed")
    failures = [(baseline, actual) for baseline, actual in zip(expected, records) if baseline != actual]
    if failures:
        print(json.dumps(failures[0]), file=sys.stderr)
        print(f"{len(failures)}/{len(records)} public CLI cases differ", file=sys.stderr)
        return 1
    print(f"{len(records)}/{len(records)} public CLI cases equal")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
