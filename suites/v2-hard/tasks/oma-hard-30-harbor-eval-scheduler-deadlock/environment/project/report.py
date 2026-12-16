"""Read-only report over the durable part of a scheduler result journal."""

import argparse, json
from pathlib import Path
from collections import Counter


def records(path):
    if not path.exists():
        return
    with path.open("rb") as stream:
        for i, line in enumerate(stream, 1):
            if not line.endswith(b"\n"):
                return
            try:
                yield json.loads(line)
            except ValueError as err:
                raise ValueError(f"line {i}: invalid journal record") from err


def counts(path, split):
    result = Counter()
    seen = set()
    for r in records(path):
        key = (r["split"], r["id"], r["attempt"])
        if r["split"] != split or key in seen:
            continue
        seen.add(key)
        result[r["status"]] += 1
    return {status: result[status] for status in ("pass", "fail", "timeout")}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("state", type=Path)
    p.add_argument("--split", choices=["dev", "holdout"], required=True)
    args = p.parse_args(argv)
    print(json.dumps(counts(args.state / "results.jsonl", args.split)))


if __name__ == "__main__":
    main()
