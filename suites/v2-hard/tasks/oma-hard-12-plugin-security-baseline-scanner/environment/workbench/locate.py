from pathlib import Path, PurePosixPath


def entry(root, name):
    rel = PurePosixPath(name)
    if rel.is_absolute():
        return None
    target = root
    for part in rel.parts:
        target = target / part
        if target.is_symlink() and not target.exists():
            return None
    return target if target.is_file() else None
