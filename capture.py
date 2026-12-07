import argparse
import csv
from hashlib import sha256
import json
import os
from pathlib import Path
import pstats
import sqlite3
from statistics import median
import subprocess
import sys
from time import perf_counter_ns

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "feed.jsonl"
ORACLE = (ROOT / "oracle.json").read_bytes()
ENV = {"PATH": os.environ.get("PATH", ""), "PYTHONHASHSEED": "0", "PYTHONDONTWRITEBYTECODE": "1", "LC_ALL": "C"}


def execute(program, feed, profile=None):
    command = [sys.executable, "-B"]
    if profile is not None:
        command += ["-m", "cProfile", "-o", str(profile)]
    command += [str(program), str(feed)]
    start = perf_counter_ns()
    run = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=ENV, timeout=10)
    elapsed = (perf_counter_ns() - start) / 1_000_000
    return run, elapsed


def checked(program, feed=DATA, profile=None):
    run, elapsed = execute(program, feed, profile)
    if run.returncode != 0 or run.stderr or run.stdout != ORACLE:
        raise SystemExit(f"oracle rejected status={run.returncode} output_bytes={len(run.stdout)}: {run.stderr.decode()[:160]}")
    return {"ms": elapsed, "rows": json.loads(run.stdout)["rows"], "errors": 0,
            "stdout_sha256": sha256(run.stdout).hexdigest(), "feed_sha256": sha256(feed.read_bytes()).hexdigest(),
            "source_sha256": sha256(program.read_bytes()).hexdigest()}


def record(path, obj):
    path.write_text(json.dumps(obj, indent=2, sort_keys=True) + "\n")
    print(json.dumps(obj, sort_keys=True))


def profile(program, prefix):
    raw = prefix.with_suffix(".pstats")
    observations = checked(program, profile=raw)
    stats = pstats.Stats(str(raw))
    with prefix.with_suffix(".csv").open("w", newline="") as target:
        writer = csv.writer(target)
        writer.writerow(["file", "line", "symbol", "calls", "primitive_calls", "self_seconds", "cumulative_seconds"])
        for (path, line, symbol), (primitive, calls, own, total, _) in sorted(stats.stats.items()):
            writer.writerow([path, line, symbol, calls, primitive, own, total])
    interesting = sorted(((part[2], values[1], values[2], values[3]) for part, values in stats.stats.items()),
                         key=lambda row: row[2], reverse=True)
    observations.pop("ms")
    observations.update(profile_elapsed_cpu_seconds=stats.total_tt, raw_profile_sha256=sha256(raw.read_bytes()).hexdigest(),
                        hot_symbols=interesting[:12])
    record(prefix.with_suffix(".json"), observations)


def compare(before, after, output):
    runs = {"before": [], "after": []}
    for _ in range(7):
        runs["before"].append(checked(before))
        runs["after"].append(checked(after))
    groups = {side: [row["ms"] for row in rows] for side, rows in runs.items()}
    summaries = {side: {"median_ms": median(values), "min_ms": min(values), "max_ms": max(values)}
                 for side, values in groups.items()}
    baseline = summaries["before"]["median_ms"]
    post = summaries["after"]["median_ms"]
    result = {"summaries": summaries, "reduction_percent": 100 * (baseline - post) / baseline, "runs": runs,
              "settings": {"program": sys.executable, "interpreter": sys.version.split()[0], "environment": ENV,
                           "profiled": False, "order": ["before", "after"], "timeout_seconds": 10}}
    record(output, result)


def compare_profiles(before, after, database):
    with sqlite3.connect(database) as connection:
        connection.execute("CREATE TABLE IF NOT EXISTS profile (side, file, line, symbol, calls INTEGER, primitive_calls INTEGER, own REAL, inclusive REAL)")
        connection.execute("DELETE FROM profile")
        for side, prefix in (("before", before), ("after", after)):
            with prefix.with_suffix(".csv").open() as source:
                rows = csv.reader(source)
                next(rows)
                connection.executemany("INSERT INTO profile VALUES (?, ?, ?, ?, ?, ?, ?, ?)", ((side, *row) for row in rows))
        for row in connection.execute("SELECT side, symbol, calls, own, inclusive FROM profile WHERE symbol IN ('canonical', 'summarize') OR symbol LIKE '%findall%' ORDER BY side, symbol"):
            print(*row, sep="\t")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("kind", choices=("profile", "compare", "reject", "diff"))
    parser.add_argument("paths", nargs="+", type=Path)
    args = parser.parse_args()
    if args.kind == "profile":
        profile(*args.paths)
    elif args.kind == "compare":
        compare(*args.paths)
    elif args.kind == "diff":
        compare_profiles(*args.paths)
    else:
        checked(*args.paths)


if __name__ == "__main__":
    main()
