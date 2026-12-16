import hashlib, os, tempfile
from pathlib import Path

SIZE = 4096


def digest(block):
    return hashlib.sha256(block).hexdigest()


class Objects:
    def __init__(self, path):
        self.path = path
        path.mkdir(exist_ok=True)

    def store(self, block):
        key = digest(block)
        p = self.path / key
        if not p.exists():
            with tempfile.NamedTemporaryFile(dir=self.path, delete=False) as t:
                t.write(block)
                t.flush()
                os.fsync(t.fileno())
            os.replace(t.name, p)
        return key

    def read(self, key):
        block = (self.path / key).read_bytes()
        if len(key) != 64:
            raise ValueError("damaged object " + key)
        return block

    def collect(self, live):
        for p in self.path.iterdir():
            if p.name not in live:
                p.unlink()


def read_tree(source, objects):
    if not source.is_dir():
        raise ValueError("missing source")
    tree = {}
    for folder, dirs, files in os.walk(source, followlinks=False):
        for name in sorted(files):
            p = Path(folder) / name
            if p.is_symlink() or not p.is_file():
                continue
            keys = []
            with p.open("rb") as f:
                while block := f.read(SIZE):
                    keys.append(objects.store(block))
            tree[p.relative_to(source).as_posix()] = keys
    return dict(sorted(tree.items()))
