#!/usr/bin/env bash
set -euo pipefail
cd /home/omarchy/workbench
cat > 'tree.py' <<'ORACLE_MODULE'
import hashlib
from pathlib import PurePosixPath


def safe(name):
    parts = name.split("/")
    if not name or "\\\\" in name or any(p in ("", ".", "..", ".git") for p in parts):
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
ORACLE_MODULE
cat > 'sources.py' <<'ORACLE_MODULE'
import os
import stat
import tarfile
import zipfile


def local(root):
    for path in sorted(root.rglob("*")):
        name = path.relative_to(root).as_posix()
        mode = path.lstat().st_mode
        if stat.S_ISDIR(mode):
            yield name, "directory", None
        elif stat.S_ISREG(mode):
            yield name, "file", path.read_bytes()
        else:
            raise ValueError("unsupported filesystem entry")


def zipped(path):
    with zipfile.ZipFile(path) as archive:
        for record in archive.infolist():
            name = record.filename
            mode = stat.S_IFMT(record.external_attr >> 16)
            if record.is_dir() and mode in (0, stat.S_IFDIR):
                yield name[:-1], "directory", None
            elif not record.is_dir() and mode in (0, stat.S_IFREG):
                yield name, "file", archive.read(record)
            else:
                raise ValueError("unsupported zip entry")


def tarred(path):
    with tarfile.open(path) as archive:
        for record in archive:
            if record.isdir():
                yield record.name, "directory", None
            elif record.isfile():
                yield record.name, "file", archive.extractfile(record).read()
            else:
                raise ValueError("unsupported tar entry")


def read(path):
    if path.is_symlink():
        raise ValueError("unexpected link")
    if path.is_dir():
        return local(path)
    if zipfile.is_zipfile(path):
        return zipped(path)
    if tarfile.is_tarfile(path):
        return tarred(path)
    raise ValueError("unknown source format")
ORACLE_MODULE
cat > 'index.py' <<'ORACLE_MODULE'
import base64
import sqlite3


def connect(state):
    db = sqlite3.connect(state / "plugins.sqlite")
    db.execute(
        "CREATE TABLE IF NOT EXISTS files (id TEXT, path TEXT, value BLOB, PRIMARY KEY(id,path))"
    )
    return db


def install(db, plugin, files, fault):
    with db:
        db.execute("DELETE FROM files WHERE id=?", (plugin,))
        if fault == "after-clear":
            raise ValueError("simulated failure")
        db.executemany(
            "INSERT INTO files VALUES (?,?,?)",
            ((plugin, name, contents) for name, contents in files.items()),
        )


def view(db, plugin):
    rows = db.execute("SELECT path,value FROM files WHERE id=?", (plugin,))
    return {path: base64.b64encode(value).decode() for path, value in rows}
ORACLE_MODULE
cat > 'service.py' <<'ORACLE_MODULE'
from git_tree import expand, entries
import hashlib
import json
import re
from contextlib import closing
from pathlib import Path
import sources
import index
from tree import collect, fingerprint


def handle(request, state):
    request = expand(request, state)
    plugin = request["id"]
    if not re.fullmatch(r"[a-z][a-z0-9.-]*", plugin) or plugin.startswith("omarchy."):
        raise ValueError("invalid plugin id")
    with closing(index.connect(state)) as db:
        if request["op"] == "read":
            return index.view(db, plugin)
        if request["op"] != "install":
            raise ValueError("unknown request")
        path = Path(request["source"])
        stream = (
            entries(path, request["commit"])
            if "commit" in request
            else sources.read(path)
        )
        files = collect(stream)
        digest = fingerprint(files)
        if (
            digest != request["expected"]
            or json.loads(files["plugin.json"])["id"] != plugin
        ):
            raise ValueError("identity mismatch")
        index.install(db, plugin, files, request.get("fault"))
        return {"id": plugin, "digest": digest, "count": len(files)}
ORACLE_MODULE
cat > 'git_tree.py' <<'ORACLE_MODULE'
"""Read the tree at a pinned local Git commit using plumbing commands."""

import os
import re
import subprocess
from pathlib import Path


def git(root, *args):
    env = {
        "PATH": os.defpath,
        "LC_ALL": "C",
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_CONFIG_GLOBAL": "/dev/null",
        "GIT_NO_LAZY_FETCH": "1",
        "GIT_ALLOW_PROTOCOL": "",
        "GIT_TERMINAL_PROMPT": "0",
    }
    proc = subprocess.run(
        ["git", "--no-replace-objects", "-C", str(root), *args],
        capture_output=True,
        env=env,
        timeout=10,
    )
    if proc.returncode:
        raise ValueError("unavailable git object")
    return proc.stdout


def entries(root, commit):
    if not isinstance(commit, str) or not re.fullmatch(r"[a-f0-9]{40}", commit):
        raise ValueError("expected full commit")
    if git(root, "cat-file", "-t", commit).strip() != b"commit":
        raise ValueError("not a commit")
    raw = git(root, "ls-tree", "-r", "-z", commit)
    for record in raw.split(b"\0"):
        if not record:
            continue
        header, path = record.split(b"\t", 1)
        mode, kind, oid = header.split(b" ")
        if mode not in (b"100644", b"100755") or kind != b"blob":
            raise ValueError("unsupported git mode")
        yield path.decode(), "file", git(root, "cat-file", "blob", oid.decode())


def expand(request, state):
    if "commit" in request and request["op"] != "install":
        raise ValueError("commit only applies to install")
    return request
ORACLE_MODULE
