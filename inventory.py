import argparse
import json
from pathlib import Path

VERSION = "inventory-cli 2.0"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--store", type=Path, required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("version")
    sub.add_parser("list")
    sub.add_parser("total")
    add = sub.add_parser("add")
    add.add_argument("id")
    add.add_argument("quantity", type=int)
    remove = sub.add_parser("remove")
    remove.add_argument("id")
    args = parser.parse_args()
    if args.command == "version":
        print(VERSION)
        return
    store = args.store
    data = json.loads(store.read_text()) if store.exists() else {}
    if args.command == "list":
        print(json.dumps([{"id": key, "quantity": data[key]} for key in sorted(data)]))
        return
    if args.command == "total":
        print(json.dumps({"total": sum(data.values())}))
        return
    if args.command == "add":
        if args.quantity < 1:
            parser.error("quantity must be positive")
        if args.id in data:
            parser.error("duplicate item")
        data[args.id] = args.quantity
    else:
        if args.id not in data:
            parser.error("unknown item")
        del data[args.id]
    store.parent.mkdir(parents=True, exist_ok=True)
    scratch = store.with_suffix(".tmp")
    scratch.write_text(json.dumps(data, sort_keys=True))
    scratch.replace(store)
    print(json.dumps({"status": args.command, "id": args.id}))


if __name__ == "__main__":
    main()
