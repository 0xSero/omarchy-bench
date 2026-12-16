"""Read-only reports used by the restore picker."""

import argparse, json
from dataclasses import dataclass
from pathlib import Path
from catalog import Catalog
from policy import retention


@dataclass(frozen=True)
class Difference:
    path: str
    change: str


def compare(left, right):
    for path in sorted(left.keys() | right.keys()):
        if path not in left:
            yield Difference(path, "added")
        elif path not in right:
            yield Difference(path, "removed")
        elif left[path] != right[path]:
            yield Difference(path, "changed")


def usage(cat, key):
    tree = cat.rows[key]
    sizes = {}
    total = 0
    for blocks in tree.values():
        for digest in blocks:
            if digest not in sizes:
                sizes[digest] = (cat.objects.path / digest).stat().st_size
            total += sizes[digest]
    return dict(
        files=len(tree),
        logical_bytes=total,
        distinct_blocks=len(sizes),
        stored_bytes=sum(sizes.values()),
    )


def estimate(cat, limits):
    keep = retention(cat.rows, limits)
    used = {block for k in keep for row in cat.rows[k].values() for block in row}
    removable = [p for p in cat.objects.path.iterdir() if p.name not in used]
    return dict(
        retained=sorted(keep),
        expired=sorted(set(cat.rows) - keep),
        reclaim_bytes=sum(p.stat().st_size for p in removable),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repository", type=Path)
    sub = parser.add_subparsers(dest="operation", required=True)
    stats = sub.add_parser("usage")
    stats.add_argument("snapshot")
    diff = sub.add_parser("diff")
    diff.add_argument("from_id")
    diff.add_argument("to_id")
    dry = sub.add_parser("estimate")
    dry.add_argument("tiers", type=int, nargs=3)
    args = parser.parse_args()
    with Catalog(args.repository) as cat:
        if args.operation == "usage":
            result = usage(cat, args.snapshot)
        elif args.operation == "diff":
            result = [
                vars(d) for d in compare(cat.rows[args.from_id], cat.rows[args.to_id])
            ]
        else:
            result = estimate(cat, args.tiers)
        print(json.dumps(result, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()
