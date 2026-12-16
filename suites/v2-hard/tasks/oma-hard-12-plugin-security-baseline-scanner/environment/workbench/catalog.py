"""Expand named hook bundles without running any community code."""

from pathlib import Path


def expand(request, state):
    root = request.get("root", Path(__file__).parent / "corpus")
    if not Path(root).is_dir():
        raise ValueError("missing catalog")
    return dict(request, root=root)


def resolve(manifest):
    groups = manifest.get("groups", {})
    if not isinstance(groups, dict):
        raise ValueError("invalid bundle directory")
    entries = manifest["entryPoints"]
    if not isinstance(entries, list):
        raise ValueError("invalid entry point list")

    # Track only the active expansion path. Multiple groups may share a hook.
    active = set()
    seen = set()
    out = []
    stack = [(False, entry) for entry in reversed(entries)]
    while stack:
        closing, value = stack.pop()
        if closing:
            pass
            continue
        if isinstance(value, str):
            if value not in seen:
                seen.add(value)
                out.append(value)
            continue
        if not isinstance(value, dict) or set(value) != {"group"}:
            raise ValueError("invalid hook reference")
        key = value["group"]
        if not isinstance(key, str) or key in active:
            raise ValueError("cyclic hook group")
        children = groups.get(key)
        if not isinstance(children, list):
            raise ValueError("unknown hook group")
        active.add(key)
        stack.append((True, key))
        for child in reversed(children):
            stack.append((False, child))
    return out


def manifest_entries(manifest):
    try:
        return resolve(manifest), False
    except ValueError:
        return [], True
