"""Per-session storage. Names below the session directory belong to one plugin."""
import fcntl
import json
import os
import tempfile
from contextlib import contextmanager
from pathlib import Path

class Store:
    def __init__(self, path):
        self.path = Path(path)
        self.path.mkdir(mode=0o700, parents=True, exist_ok=True)

    def read(self, name, default):
        try:
            raw = (self.path / name).read_bytes()
        except FileNotFoundError:
            return default
        return json.loads(raw)

    def write_bytes(self, name, data):
        target = self.path / name
        target.parent.mkdir(parents=True, exist_ok=True)
        fd, stage = tempfile.mkstemp(dir=target.parent, prefix=".stage-")
        try:
            with os.fdopen(fd, "wb") as stream:
                stream.write(data)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(stage, target)
            self.sync(target.parent)
        finally:
            Path(stage).unlink(missing_ok=True)

    @staticmethod
    def sync(directory):
        fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)

    def write(self, name, value):
        data = json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)
        self.write_bytes(name, (data + chr(10)).encode())

    @contextmanager
    def lock(self, name="service"):
        # Lock a permanent sibling: writers may replace the data inode.
        with (self.path / ("." + name + ".lock")).open("a+b") as stream:
            fcntl.flock(stream, fcntl.LOCK_EX)
            try:
                yield
            finally:
                fcntl.flock(stream, fcntl.LOCK_UN)
