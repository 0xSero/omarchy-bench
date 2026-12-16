#!/usr/bin/env bash
set -euo pipefail
cd '/home/omarchy/src/folio-listing'
cat > listing.py <<'FILE_EOF'
import json
from pathlib import Path
import re
import sys


def key(path):
    parts = re.split(r"([0-9]+)", path.name.casefold())
    natural = tuple((int(s), len(s)) if i % 2 else s for i, s in enumerate(parts))
    return (path.is_symlink() or not path.is_dir(), natural, path.name)


entries = Path(sys.argv[1]).iterdir()
visible = (p for p in entries if "--all" in sys.argv[2:] or not p.name.startswith("."))
print(json.dumps([p.name for p in sorted(visible, key=key)]))
FILE_EOF

