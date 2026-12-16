import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess

root = Path("/usr/share/omarchy")
expected = "66a557b3da49ec1720c217b6b7b8b20ee6ea3b66748dc0731fb78cad04d6449f"
assert subprocess.check_output(["pacman", "-Q", "omarchy"], text=True).strip() == "omarchy 4.6.0-1"
digest = hashlib.sha256()
for path in [root, *sorted(root.rglob("*"))]:
    st = path.lstat()
    entry = [str(path.relative_to(root)), st.st_mode, st.st_uid, st.st_gid]
    if stat.S_ISREG(st.st_mode):
        with path.open("rb") as source:
            entry.append(hashlib.file_digest(source, "sha256").hexdigest())
    elif path.is_symlink():
        entry.append(os.readlink(path))
    digest.update(json.dumps(entry).encode() + b"\n")
assert digest.hexdigest() == expected, "Packaged Omarchy tree changed"
print("PASS packaged Omarchy integrity")
