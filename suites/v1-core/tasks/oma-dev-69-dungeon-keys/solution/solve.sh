#!/usr/bin/env bash
set -euo pipefail
cd '/home/omarchy/src/dungeon-keys'
cat > engine.py <<'FILE_EOF'
from collections import deque


def transform(grid):
    start = next((r, row.index("S")) for r, row in enumerate(grid) if "S" in row)
    queue = deque([(*start, 0, "")])
    seen = {(*start, 0)}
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
            state = y, x, held
            if state not in seen:
                seen.add(state)
                queue.append((*state, path + move))
    return None
FILE_EOF

