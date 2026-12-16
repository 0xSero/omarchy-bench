"""Offline desktop event recorder. It never dispatches system commands."""

import json
import os
import sys
import tempfile
from pathlib import Path


def emit(action, values):
    print(json.dumps({"action": action, "argv": values}, ensure_ascii=False))


def preview(directory, value):
    name = str(Path(directory) / "preview-current")
    descriptor = os.open(
        name, os.O_CREAT | os.O_WRONLY | os.O_TRUNC | os.O_NOFOLLOW, 0o600
    )
    try:
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(value.encode())
            stream.flush()
            os.fsync(stream.fileno())
    except BaseException:
        Path(name).unlink(missing_ok=True)
        raise
    emit("preview", [name])


if __name__ == "__main__":
    action, *values = sys.argv[1:]
    if action == "preview":
        preview(*values)
    else:
        emit(action, values)
