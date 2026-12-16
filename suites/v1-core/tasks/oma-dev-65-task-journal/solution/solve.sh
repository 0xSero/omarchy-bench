#!/usr/bin/env bash
set -euo pipefail
cd '/home/omarchy/src/task-journal'
cat > tasks.py <<'FILE_EOF'
import json
import sqlite3
import sys


def main(database, action, *args):
    with sqlite3.connect(database) as db:
        db.execute(
            "CREATE TABLE IF NOT EXISTS tasks(id INTEGER PRIMARY KEY,title TEXT,done INTEGER DEFAULT 0)"
        )
        if action == "add":
            row = db.execute("INSERT INTO tasks(title,done) VALUES(?,0)", (args[0],))
            print(row.lastrowid)
        elif action in {"done", "undo"}:
            row = db.execute("UPDATE tasks SET done=? WHERE id=?", (action == "done", args[0]))
            return 0 if row.rowcount else 2
        elif action == "list":
            rows = db.execute("SELECT id,title,done FROM tasks ORDER BY done,id")
            print(json.dumps([{"id": i, "title": t, "done": bool(d)} for i, t, d in rows]))
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
FILE_EOF

