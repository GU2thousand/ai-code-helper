import argparse
import json
from pathlib import Path
import sys

MAGIC = "pldg/1"


def archive(events, stream):
    print(MAGIC, file=stream)
    for event in events:
        print(
            json.dumps(event, ensure_ascii=False, sort_keys=True, separators=(",", ":")),
            file=stream,
        )


def restore(stream):
    if stream.readline().rstrip("\n") != MAGIC:
        raise ValueError("unrecognized ledger format")
    return [json.loads(line) for line in stream]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["archive", "restore"])
    parser.add_argument("path", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "archive":
            events = json.load(sys.stdin)
            with args.path.open("w", encoding="utf-8", newline="\n") as destination:
                archive(events, destination)
        else:
            with args.path.open(encoding="utf-8") as source:
                json.dump(restore(source), sys.stdout, ensure_ascii=False)
    except (OSError, ValueError) as error:
        parser.exit(2, f"{error}\n")


if __name__ == "__main__":
    main()
