#!/usr/bin/env bash
set -euo pipefail
cd /home/omarchy/workbench
cat > 'journal.py' <<'ORACLE_MODULE'
import hashlib
import json


def rows(root, file):
    with (root / file).open() as stream:
        return [json.loads(line) for line in stream if line.strip()]


def chain(root):
    capture = json.loads((root / "capture.json").read_text())
    known = {}
    for record in rows(root, "journal.jsonl"):
        digest = record.pop("hash")
        raw = json.dumps(record, sort_keys=True, separators=(",", ":")).encode()
        if (
            record["boot"] == capture["boot"]
            and hashlib.sha256(raw).hexdigest() == digest
        ):
            known[digest] = record
    events = []
    current = capture["head"]
    seen = set()
    while current != "0" * 64:
        if current in seen or current not in known:
            raise ValueError("unanchored journal")
        seen.add(current)
        event = known[current]
        events.append(event)
        current = event["prev"]
    events.reverse()
    if not events:
        raise ValueError("empty case")
    if any(
        b["seq"] != a["seq"] + 1 or b["at"] <= a["at"]
        for a, b in zip(events, events[1:])
    ):
        raise ValueError("invalid event order")
    return events
ORACLE_MODULE
cat > 'evidence.py' <<'ORACLE_MODULE'
import hashlib
from pathlib import PurePosixPath
from journal import rows


def one(rows, **keys):
    found = [r for r in rows if all(r.get(k) == v for k, v in keys.items())]
    if len(found) != 1:
        raise ValueError("ambiguous or missing evidence")
    return found[0]


def incident(root, events):
    packages = rows(root, "mtree.jsonl")
    processes = rows(root, "process.jsonl")
    candidates = []
    for install in (e for e in events if e["event"] == "install"):
        for spawn in (
            e for e in events if e["event"] == "spawn" and e["seq"] > install["seq"]
        ):
            matches = [
                r
                for r in packages
                if (r["package"], r["file"], r["status"])
                == (install["subject"], spawn["subject"], "changed")
            ]
            if not matches:
                continue
            procs = [
                r
                for r in processes
                if r["boot"] == spawn["boot"]
                and r["pid"] == spawn["pid"]
                and r["ppid"] == install["pid"]
                and r["exe"] == spawn["subject"]
                and r["deleted"] is True
            ]
            candidates.extend((install, spawn) for _ in matches for _ in procs)
    if len(candidates) != 1:
        raise ValueError("ambiguous installation chain")
    install, spawn = candidates[0]
    changes = [
        e
        for e in events
        if e["pid"] == spawn["pid"]
        and e["seq"] > spawn["seq"]
        and e["event"] in ("timer", "path", "extension")
    ]
    if sorted(e["event"] for e in changes) != ["extension", "path", "timer"]:
        raise ValueError("incomplete persistence evidence")
    return [install, spawn, *changes]


def correlate(root, events):
    install, spawn, *changes = events
    home = root / "home"
    if home.is_symlink() or not home.is_dir():
        raise ValueError("unexpected evidence root")
    plan = []
    for e in changes:
        if e["pid"] != spawn["pid"]:
            raise ValueError("unrelated actor")
        kind = e["event"]
        file = ("shell" if kind == "path" else kind) + ".jsonl"
        subject = e["subject"]
        if any(p in ("", ".", "..") for p in subject.split("/")):
            raise ValueError("invalid evidence path")
        record = one(rows(root, file), boot=e["boot"], pid=e["pid"], path=subject)
        path = home
        for part in PurePosixPath(subject).parts:
            path = path / part
            if path.is_symlink():
                raise ValueError("unexpected link")
        raw = path.read_bytes()
        if kind == "path":
            target = record["line"].encode()
            lines = raw.splitlines(keepends=True)
            selected = [
                i for i, line in enumerate(lines) if line.rstrip(b"\r\n") == target
            ]
            if len(selected) != 1:
                raise ValueError("shell evidence mismatch")
            del lines[selected[0]]
            plan.append((subject, b"".join(lines)))
        else:
            if hashlib.sha256(raw).hexdigest() != record["sha"]:
                raise ValueError("file evidence mismatch")
            plan.append((subject, None))
    return plan
ORACLE_MODULE
cat > 'service.py' <<'ORACLE_MODULE'
from pathlib import Path
from journal import chain
from evidence import correlate, incident
from store import atomic_bytes


def handle(request, state):
    root = Path(request.get("case", Path(__file__).parent / "capture"))
    events = incident(root, chain(root))
    plan = correlate(root, events)
    if request["op"] not in ("report", "remediate"):
        raise ValueError("invalid operation")
    if request["op"] == "remediate":
        for name, value in plan:
            path = root / "home" / name
            if value is None:
                path.unlink()
            else:
                atomic_bytes(path, value)
    result = []
    for e, cause in zip(events, [None, events[0]["seq"], *[events[1]["seq"]] * 3]):
        result.append(
            {k: e[k] for k in ("seq", "at", "event", "subject")} | {"cause": cause}
        )
    return {
        "timeline": result,
        "removed": sorted(n for n, v in plan if v is None),
        "edited": sorted(n for n, v in plan if v is not None),
    }
ORACLE_MODULE
