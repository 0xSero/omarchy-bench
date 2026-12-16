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
    raw = git(root, "ls-tree", "-r", "-z", "HEAD")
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
