#!/usr/bin/env bash
set -euo pipefail
cd '/home/omarchy/src/media-playlist'
cat > playlist.py <<'FILE_EOF'
import json
from pathlib import Path
import re
import sys


def load(playlist):
    tracks = {}
    for line in playlist.read_text(encoding="utf-8-sig").splitlines():
        name = line.strip()
        if not name or name.startswith("#") or re.match(r"[a-zA-Z][a-zA-Z0-9+.-]*:", name):
            continue
        path = (playlist.parent / name).resolve()
        if path.is_file():
            tracks[str(path)] = None
    return list(tracks)


print(json.dumps(load(Path(sys.argv[1]))))
FILE_EOF

