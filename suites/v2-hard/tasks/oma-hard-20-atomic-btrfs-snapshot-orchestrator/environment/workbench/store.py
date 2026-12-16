"""A small durable JSON store for desktop daemons with multiple callers."""

import fcntl
import json
import os
import tempfile
from contextlib import contextmanager
from pathlib import Path


def sync_directory(path):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def atomic_bytes(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    descriptor, temporary = tempfile.mkstemp(prefix=".pending-", dir=path.parent)
    try:
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(value)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
        sync_directory(path.parent)
    finally:
        Path(temporary).unlink(missing_ok=True)


class Document:
    def __init__(self, path):
        self.path = Path(path)
        self.guard = self.path.with_suffix(".lock")

    @contextmanager
    def lock(self):
        descriptor = os.open(self.guard, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
        try:
            fcntl.flock(descriptor, fcntl.LOCK_EX)
            yield
        finally:
            os.close(descriptor)

    def read(self, default):
        try:
            raw = self.path.read_bytes()
        except FileNotFoundError:
            return default
        value = json.loads(raw)
        if not isinstance(value, type(default)):
            raise ValueError("unexpected document type")
        return value

    def write(self, value):
        raw = json.dumps(value, sort_keys=True, ensure_ascii=False)
        atomic_bytes(self.path, (raw + "\n").encode())
