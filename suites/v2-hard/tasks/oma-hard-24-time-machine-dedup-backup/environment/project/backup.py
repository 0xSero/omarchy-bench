import argparse, json
from pathlib import Path
from catalog import Catalog
from snapshots import snapshot, prune, restore


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("repository", type=Path)
    sub = p.add_subparsers(dest="operation", required=True)
    snap = sub.add_parser("snapshot")
    snap.add_argument("source", type=Path)
    snap.add_argument("time")
    sub.add_parser("stats")
    gc = sub.add_parser("prune")
    gc.add_argument("limits", type=int, nargs=3)
    read = sub.add_parser("restore")
    read.add_argument("key")
    read.add_argument("dest", type=Path)
    args = p.parse_args(argv)
    with Catalog(args.repository) as cat:
        if args.operation == "snapshot":
            snapshot(cat, args.source, args.time)
        elif args.operation == "prune":
            prune(cat, args.limits)
        elif args.operation == "restore":
            restore(cat, args.key, args.dest)
        else:
            print(json.dumps(dict(snapshots=sorted(cat.rows), refs=cat.refs())))


if __name__ == "__main__":
    main()
