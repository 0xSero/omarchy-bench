#!/usr/bin/env bash
set -euo pipefail
cd '/home/omarchy/src/mine-reveal'
cat > engine.py <<'FILE_EOF'
def transform(state):
    grid = state["grid"]
    flags = set(map(tuple, state["flags"]))
    start = tuple(state["click"])
    shown = {}
    stack = [start]
    while stack:
        r, c = stack.pop()
        if (r, c) in flags or (r, c) in shown:
            continue
        if grid[r][c] == "*":
            return {"hit": True, "shown": []}
        nearby = [
            (y, x)
            for y in range(max(0, r - 1), min(len(grid), r + 2))
            for x in range(max(0, c - 1), min(len(grid[0]), c + 2))
            if (y, x) != (r, c)
        ]
        count = sum(grid[y][x] == "*" for y, x in nearby)
        shown[r, c] = count
        if count == 0:
            stack.extend(nearby)
    return {"hit": False, "shown": [[r, c, shown[r, c]] for r, c in sorted(shown)]}
FILE_EOF

