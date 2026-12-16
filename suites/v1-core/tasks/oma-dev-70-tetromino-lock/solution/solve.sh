#!/usr/bin/env bash
set -euo pipefail
cd '/home/omarchy/src/tetromino-lock'
cat > engine.py <<'FILE_EOF'
def transform(state):
    board = [list(row) for row in state["board"]]
    height, width = len(board), len(board[0])
    cells = state["cells"]
    if any(not (0 <= r < height and 0 <= c < width) or board[r][c] != "." for r, c in cells):
        return {"board": state["board"], "cleared": 0, "status": "blocked"}
    for r, c in cells:
        board[r][c] = "#"
    remaining = ["".join(row) for row in board if "." in row]
    cleared = height - len(remaining)
    return {"board": ["." * width] * cleared + remaining, "cleared": cleared, "status": "locked"}
FILE_EOF

