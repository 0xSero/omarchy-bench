FROM omarchy-sandbox:4.6
USER root
ENTRYPOINT []
SHELL ["/bin/bash", "-o", "pipefail", "-c"]
RUN mkdir -p /var/lib/oma-bench && tar --sort=name --format=gnu --numeric-owner --mtime=@0 -cf - -C /usr/share omarchy | sha256sum > /var/lib/oma-bench/share.sha256
RUN <<'SEED_PROJECT'
set -eu
mkdir -p '/home/omarchy/src/tetromino-lock'
cd '/home/omarchy/src/tetromino-lock'
cat > engine.py <<'FILE_EOF'
def transform(state):
    board = [list(row) for row in state["board"]]
    for r, c in state["cells"]:
        board[r][c] = "#"
    lines = ["".join(row) for row in board]
    full = "#" * len(board[0])
    count = int(full in lines)
    if count:
        lines.remove(full)
        lines.insert(0, "." * len(full))
    return {"board": lines, "cleared": count, "status": "locked"}
FILE_EOF
cat > tool.py <<'FILE_EOF'
import json
from pathlib import Path
import sys

from engine import transform


def main():
    payload = json.loads(Path(sys.argv[1]).read_text() if sys.argv[1:] else sys.stdin.read())
    try:
        result = transform(payload)
    except (ValueError, KeyError) as error:
        print(error, file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
FILE_EOF
cat > example.json <<'FILE_EOF'
{
  "board": [
    "#...",
    "....",
    "##..",
    "##.."
  ],
  "cells": [
    [
      2,
      2
    ],
    [
      3,
      2
    ],
    [
      2,
      3
    ],
    [
      3,
      3
    ]
  ]
}
FILE_EOF

chown -R omarchy:omarchy '/home/omarchy/src/tetromino-lock'
SEED_PROJECT
WORKDIR /home/omarchy
