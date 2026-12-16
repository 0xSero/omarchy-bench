import json, tempfile, os, fcntl
from collections import Counter
from objects import Objects


class Catalog:
    def __init__(self, root):
        self.root = root
        self.index = root / "snapshots.json"

    def __enter__(self):
        self.root.mkdir(parents=True, exist_ok=True)
        self.lock = (self.root / "lock").open("a")
        fcntl.flock(self.lock, fcntl.LOCK_EX)
        self.objects = Objects(self.root / "objects")
        self.rows = json.loads(self.index.read_text()) if self.index.exists() else {}
        if not self.rows:
            self.objects.collect(self.refs())
        return self

    def __exit__(self, *exc):
        self.lock.close()

    def commit(self):
        with tempfile.NamedTemporaryFile(mode="w", dir=self.root, delete=False) as t:
            json.dump(self.rows, t, sort_keys=True)
            t.flush()
            os.fsync(t.fileno())
        os.replace(t.name, self.index)

    def refs(self):
        refs = Counter()
        for files in self.rows.values():
            for seq in files.values():
                refs.update(set(seq))
        return refs
