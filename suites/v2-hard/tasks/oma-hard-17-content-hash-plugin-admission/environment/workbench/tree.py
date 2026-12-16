import hashlib
from pathlib import PurePosixPath


def safe(name):
    parts = name.split("/")
    if not name or "\\\\" in name or any(p in ("", "..") for p in parts):
        raise ValueError("invalid member name")
    return name


def collect(entries):
    files = {}
    dirs = set()
    for name, kind, value in entries:
        name = safe(name)
        parents = [str(p) for p in PurePosixPath(name).parents if str(p) != "."]
        if any(p in files for p in parents) or name in files:
            raise ValueError("conflicting entry")
        dirs.update(parents)
        if kind == "directory":
            dirs.add(name)
        elif kind == "file" and name not in dirs:
            files[name] = value
        else:
            raise ValueError("unsupported entry")
    return files


def fingerprint(files):
    digest = hashlib.sha256()
    for name in sorted(files, key=lambda n: n.encode()):
        path = name.encode()
        value = files[name]
        digest.update(len(path).to_bytes(4, "big"))
        digest.update(path)
        digest.update(len(value).to_bytes(8, "big"))
        digest.update(value)
    return digest.hexdigest()
