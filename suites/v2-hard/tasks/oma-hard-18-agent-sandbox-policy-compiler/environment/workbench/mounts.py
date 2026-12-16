import re


def path_under(path, root):
    if not path.startswith(root + "/"):
        raise ValueError("outside declared root")
    parts = path.split("/")[1:]
    if any(not re.fullmatch(r"[A-Za-z0-9._-]+", p) or p in (".", "..") for p in parts):
        raise ValueError("invalid mount component")
    return path


def bindings(rows, name):
    if not isinstance(rows, list):
        raise ValueError("expected mounts")
    by_target = {}
    for row in rows:
        if set(row) != {"source", "target"}:
            raise ValueError("invalid mount fields")
        source = path_under(row["source"], "/srv/plugins/" + name + "/data")
        target = path_under(row["target"], "/data")
        if any(target == p or target.startswith(p + "/") for p in by_target):
            raise ValueError("overlapping targets")
        by_target[target] = source
    return sorted(by_target.items())
