#!/usr/bin/env bash
set -euo pipefail
cd '/home/omarchy/src/tile-replay'
cat > engine.py <<'FILE_EOF'
def transform(state):
    board, direction = state["board"], state["direction"]
    vertical = direction in {"up", "down"}
    reverse = direction in {"right", "down"}
    rows = zip(*board) if vertical else board
    result, score = [], 0
    for line in rows:
        tiles = [v for v in (line[::-1] if reverse else line) if v]
        merged = []
        i = 0
        while i < len(tiles):
            value = tiles[i]
            i += 1
            if i < len(tiles) and tiles[i] == value:
                i += 1
                value *= 2
                score += value
            merged.append(value)
        merged.extend([0] * (len(line) - len(merged)))
        result.append(merged[::-1] if reverse else merged)
    if vertical:
        result = [list(line) for line in zip(*result)]
    return {"board": result, "score": score, "moved": result != board}
FILE_EOF

