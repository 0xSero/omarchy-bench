#!/usr/bin/env bash
set -euo pipefail
cd '/home/omarchy/src/gguf-shard-plan'
cat > inspect_set.py <<'FILE_EOF'
import json
from pathlib import Path
import re
import struct
import sys


def inspect(directory, stem):
    pattern = re.compile(re.escape(stem) + r"-(\d{5})-of-(\d{5})\.gguf", re.ASCII)
    entries = {}
    total = None
    tensors = 0
    for path in directory.iterdir():
        if not path.is_file() or not (
            path.name.startswith(stem + "-") and path.name.endswith(".gguf")
        ):
            continue
        match = pattern.fullmatch(path.name)
        if not match:
            raise ValueError(path.name)
        index, count = map(int, match.groups())
        if not 1 <= index <= count or total not in (None, count):
            raise ValueError("inconsistent shard count")
        total = count
        with path.open("rb") as stream:
            magic, version, size, _ = struct.unpack("<4sIQQ", stream.read(24))
        if (magic, version) != (b"GGUF", 3):
            raise ValueError("unsupported header")
        entries[index] = path.name
        tensors += size
    if not entries or len(entries) != total:
        raise ValueError("incomplete set")
    return {"entry": entries[1], "shards": total, "tensors": tensors}


if __name__ == "__main__":
    try:
        print(json.dumps(inspect(Path(sys.argv[1]), sys.argv[2])))
    except (OSError, ValueError, struct.error) as error:
        print(error, file=sys.stderr)
        sys.exit(2)
FILE_EOF

