FROM omarchy-sandbox:4.6
USER root
ENTRYPOINT []
SHELL ["/bin/bash", "-o", "pipefail", "-c"]
RUN mkdir -p /var/lib/oma-bench && tar --sort=name --format=gnu --numeric-owner --mtime=@0 -cf - -C /usr/share omarchy | sha256sum > /var/lib/oma-bench/share.sha256
RUN <<'SEED_PROJECT'
set -eu
mkdir -p '/home/omarchy/src/dungeon-keys'
cd '/home/omarchy/src/dungeon-keys'
cat > engine.py <<'FILE_EOF'
from collections import deque


def transform(grid):
    start = next((r, row.index("S")) for r, row in enumerate(grid) if "S" in row)
    queue = deque([(*start, 0, "")])
    seen = {start}
    while queue:
        r, c, keys, path = queue.popleft()
        for dr, dc, move in [(-1, 0, "U"), (0, -1, "L"), (1, 0, "D"), (0, 1, "R")]:
            y, x = r + dr, c + dc
            if not (0 <= y < len(grid) and 0 <= x < len(grid[0])):
                continue
            tile = grid[y][x]
            if tile == "E":
                return path + move
            if tile == "#" or (tile in "ABCDF" and not keys & (1 << (ord(tile) - ord("A")))):
                continue
            held = keys | (1 << (ord(tile) - ord("a"))) if tile in "abcdef" else keys
            state = y, x
            if state not in seen:
                seen.add(state)
                queue.append((*state, held, path + move))
    return None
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
[
  "a.SAE"
]
FILE_EOF

chown -R omarchy:omarchy '/home/omarchy/src/dungeon-keys'
SEED_PROJECT
WORKDIR /home/omarchy
