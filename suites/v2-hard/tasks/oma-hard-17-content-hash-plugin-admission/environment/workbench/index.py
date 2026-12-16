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
        db.commit()
        if fault == "after-clear":
            raise ValueError("simulated failure")
        db.executemany(
            "INSERT INTO files VALUES (?,?,?)",
            ((plugin, name, contents) for name, contents in files.items()),
        )


def view(db, plugin):
    rows = db.execute("SELECT path,value FROM files WHERE id=?", (plugin,))
    return {path: base64.b64encode(value).decode() for path, value in rows}
