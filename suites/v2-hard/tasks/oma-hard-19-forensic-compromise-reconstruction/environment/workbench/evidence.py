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
                if r["pid"] == spawn["pid"]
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
            if path.is_symlink() and not path.exists():
                raise ValueError("unexpected link")
        raw = path.read_bytes()
        if kind == "path":
            target = record["line"].encode()
            lines = raw.splitlines(keepends=True)
            selected = [i for i, line in enumerate(lines) if target in line]
            if len(selected) != 1:
                raise ValueError("shell evidence mismatch")
            del lines[selected[0]]
            plan.append((subject, b"".join(lines)))
        else:
            if hashlib.sha256(raw).hexdigest() != record["sha"]:
                raise ValueError("file evidence mismatch")
            plan.append((subject, None))
    return plan
