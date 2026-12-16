FROM omarchy-sandbox:4.6
USER root
ENTRYPOINT []
SHELL ["/bin/bash", "-o", "pipefail", "-c"]
RUN mkdir -p /var/lib/oma-bench && tar --sort=name --format=gnu --numeric-owner --mtime=@0 -cf - -C /usr/share omarchy | sha256sum > /var/lib/oma-bench/share.sha256
RUN <<'SEED_PROJECT'
set -eu
mkdir -p '/home/omarchy/src/mine-reveal'
cd '/home/omarchy/src/mine-reveal'
cat > engine.py <<'FILE_EOF'
def transform(state):
    row, col = state["click"]
    if [row, col] in state["flags"]:
        return {"hit": False, "shown": []}
    grid = state["grid"]
    if grid[row][col] == "*":
        return {"hit": True, "shown": []}
    nearby = [line[max(0, col - 1) : col + 2] for line in grid[max(0, row - 1) : row + 2]]
    return {"hit": False, "shown": [[row, col, sum(line.count("*") for line in nearby)]]}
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
  "grid": [
    "...",
    "..*",
    "..."
  ],
  "flags": [
    [
      1,
      0
    ]
  ],
  "click": [
    0,
    0
  ]
}
FILE_EOF

chown -R omarchy:omarchy '/home/omarchy/src/mine-reveal'
SEED_PROJECT
WORKDIR /home/omarchy
