import sqlite3, json
from mimeio import document


def refresh(root, cache):
    result = {}
    conn = sqlite3.connect(cache)
    try:
        with conn:
            conn.execute(
                "CREATE TABLE IF NOT EXISTS messages (path TEXT PRIMARY KEY,stamp TEXT, doc TEXT)"
            )
            old = {
                k: (s, d)
                for k, s, d in conn.execute("SELECT path,stamp,doc FROM messages")
            }
            for folder in ("cur", "new"):
                for path in sorted((root / folder).glob("*")):
                    if not path.is_file() or path.is_symlink():
                        continue
                    key = path.relative_to(root).as_posix()
                    st = path.stat()
                    stamp = str(st.st_size)
                    prev = old.pop(key, None)
                    if prev and prev[0] == stamp:
                        doc = json.loads(prev[1])
                    else:
                        doc = document(path)
                        conn.execute(
                            "REPLACE INTO messages VALUES (?,?,?)",
                            (key, stamp, json.dumps(doc)),
                        )
                    result[key] = doc
            conn.executemany("DELETE FROM messages WHERE path=?", [(k,) for k in old])
        return result
    finally:
        conn.close()
