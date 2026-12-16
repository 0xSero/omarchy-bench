"""Fingerprint the distribution payload, including external targets of executable links."""
import hashlib
import os
import stat
from pathlib import Path

def fingerprint(root=Path("/usr/share/omarchy")):
    digest = hashlib.sha256()
    for path in sorted([root, *root.rglob("*")]):
        info = path.lstat()
        fields = [str(path.relative_to(root)), str(info.st_mode), str(info.st_uid), str(info.st_gid)]
        if stat.S_ISLNK(info.st_mode):
            fields.append(os.readlink(path))
        if path.is_file():
            with path.open("rb") as stream:
                fields.append(hashlib.file_digest(stream, "sha256").hexdigest())
        for field in fields:
            digest.update(os.fsencode(field) + b"\0")
    return digest.hexdigest()

if __name__ == "__main__":
    print(fingerprint())
