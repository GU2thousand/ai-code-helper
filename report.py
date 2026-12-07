import argparse
from collections import Counter
from functools import lru_cache
import json
import re
import sys
import unicodedata


def canonical(raw):
    name = unicodedata.normalize("NFKC", raw).casefold()
    return " ".join(re.findall(r"[^\W_]+", name))


def summarize(path):
    cached_canonical = lru_cache(maxsize=256)(canonical)
    totals = Counter()
    rows = 0
    with open(path, encoding="utf-8") as source:
        for line in source:
            parcel = json.loads(line)
            if not isinstance(parcel.get("label"), str) or type(parcel.get("count")) is not int:
                raise ValueError("invalid parcel fields")
            raw_label = parcel["label"]
            label = cached_canonical(raw_label) if len(raw_label) <= 512 else canonical(raw_label)
            totals[label] += parcel["count"]
            rows += 1
    return {"rows": rows, "totals": dict(totals)}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("source")
    args = parser.parse_args()
    try:
        output = summarize(args.source)
    except (OSError, ValueError, AttributeError) as exc:
        print(f"report: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(output, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
