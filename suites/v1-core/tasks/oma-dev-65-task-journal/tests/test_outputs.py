import json
from pathlib import Path
import subprocess


ROOT = Path("/home/omarchy/src/task-journal")


def test_system_tree_integrity():
    actual = subprocess.check_output(
        [
            "bash",
            "-o",
            "pipefail",
            "-c",
            "tar --sort=name --format=gnu --numeric-owner --mtime=@0 -cf - -C /usr/share omarchy | sha256sum",
        ],
        text=True,
    )
    assert actual == Path("/var/lib/oma-bench/share.sha256").read_text()


import sqlite3


def run(db, *args):
    return subprocess.run(
        ["python3", ROOT / "tasks.py", db, *args], capture_output=True, text=True, timeout=5
    )


def test_fresh(tmp_path):
    db = tmp_path / "notes.db"
    p = run(db, "list")
    assert p.returncode == 0 and json.loads(p.stdout) == []
    assert run(db, "undo", "333").returncode == 2


def test_history(tmp_path):
    db = tmp_path / "moved journal.db"
    with sqlite3.connect(db) as con:
        con.execute(
            "CREATE TABLE tasks(id INTEGER PRIMARY KEY,title TEXT,done INTEGER DEFAULT 0)"
        )
        con.execute("INSERT INTO tasks VALUES(42,'mail',1)")
    title = "Yuki’s '測試' list"
    add = run(db, "add", title)
    assert add.returncode == 0
    key = int(add.stdout)
    assert key > 42
    old = {"id": 42, "title": "mail", "done": True}
    fresh = {"id": key, "title": title, "done": False}
    p = run(db, "list")
    assert p.returncode == 0
    assert json.loads(p.stdout) == [fresh, old]
    assert type(json.loads(p.stdout)[0]["done"]) is bool
    for op in ["done", "done"]:
        p = run(db, op, str(key))
        assert (p.returncode, p.stdout) == (0, "")
    assert json.loads(run(db, "list").stdout) == [old, {**fresh, "done": True}]
    assert run(db, "undo", str(key)).returncode == 0
    assert json.loads(run(db, "list").stdout) == [fresh, old]
