import json
from pathlib import Path
import random
import statistics
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
SIZES = {"small": 24, "target": 1200}
TRIALS = 5


def run(command, path, payload=None):
    return subprocess.run(
        [sys.executable, "-B", str(ROOT / "ledger.py"), command, str(path)],
        input=payload, cwd=ROOT, encoding="utf-8", capture_output=True, timeout=10,
    )


def workload(size, trial):
    rng = random.Random(5719 + trial)
    events = []
    for index in range(size):
        if index % 5 == 4:
            events.append(events[-1])
            continue
        events.append({
            "warehouse": rng.choice(["greenway", "portside", "förde", "高雄"]),
            "route": "inventory-ready",
            "sequence": index,
            "batch": index // 40,
            "state": ["held", "released", "held"],
            "labels": {"shift": "overnight", "team": "operations"},
        })
    return events


def round_trip(path, events):
    written = run("archive", path, json.dumps(events, ensure_ascii=False))
    if written.returncode:
        return False
    read = run("restore", path)
    return read.returncode == 0 and json.loads(read.stdout) == events


def benchmark(name):
    size = SIZES[name]
    errors = 0
    byte_counts = []
    with tempfile.TemporaryDirectory() as tmp:
        file = Path(tmp) / "events.pldg"
        for trial in range(TRIALS):
            errors += not round_trip(file, workload(size, trial))
            byte_counts.append(file.stat().st_size if file.exists() else 0)
    print(json.dumps({
        "case": name,
        "events_per_trial": size,
        "work_count": TRIALS * size,
        "error_count": errors,
        "byte_counts": byte_counts,
        "median_bytes": int(statistics.median(byte_counts)),
    }))
    return int(errors != 0)


def check():
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "events.pldg"
        entry = {"warehouse": "高雄", "labels": {"literal": ":,\n"}, "sequence": 7}
        cases = {
            "empty ledger": [],
            "duplicate occurrences survive": [entry, entry],
            "order and Unicode survive": [entry, {"sequence": 9}, entry],
        }
        outcomes = {name: round_trip(path, rows) for name, rows in cases.items()}
        path.write_text('pldg/1\n{"sequence": 1}\n{"sequence": 1}\n', encoding="utf-8")
        legacy = run("restore", path)
        outcomes["legacy ledger"] = legacy.returncode == 0 and json.loads(legacy.stdout) == [
            {"sequence": 1}, {"sequence": 1}
        ]
        path.write_text("bad-header\n", encoding="utf-8")
        bad = run("restore", path)
        outcomes["bad header"] = bad.returncode == 2 and "unrecognized" in bad.stderr
    print(json.dumps(outcomes))
    return int(not all(outcomes.values()))


if __name__ == "__main__":
    if sys.argv[1:] == ["check"]:
        raise SystemExit(check())
    if len(sys.argv) == 3 and sys.argv[1] == "bench":
        raise SystemExit(benchmark(sys.argv[2]))
    raise SystemExit("expected check or bench small|target")
