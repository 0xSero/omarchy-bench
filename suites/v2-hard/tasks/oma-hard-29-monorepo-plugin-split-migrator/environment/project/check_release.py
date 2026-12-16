"""Verify a set of published refs without trusting the exporter or its cache."""

import json, sys, subprocess
from pathlib import Path
from gitio import Git


def inspect(directory):
    manifest = json.loads((directory / "snapshots.json").read_text())
    issues = []
    for name, expected in sorted(manifest.items()):
        root = directory / name
        if not root.is_dir():
            issues.append((name, "missing repository"))
            continue
        repo = Git(root)
        for field, ref in [("commit", "HEAD"), ("tree", "HEAD^{tree}")]:
            try:
                actual = repo.oid("rev-parse", ref)
            except ValueError as err:
                issues.append((name, str(err)))
                continue
            if actual != expected[field]:
                issues.append((name, field + " differs from snapshot"))
        if repo.oid("status", "--porcelain"):
            issues.append((name, "working tree differs from snapshot"))
        check = subprocess.run(
            ["omarchy-plugin-validate", str(root)], capture_output=True, text=True
        )
        if check.returncode:
            issues.append((name, check.stderr.strip()))
    return issues


if __name__ == "__main__":
    issues = inspect(Path(sys.argv[1]))
    for name, problem in issues:
        print(f"{name}: {problem}", file=sys.stderr)
    raise SystemExit(bool(issues))
