#!/usr/bin/env bash
set -euo pipefail
cd '/home/omarchy/src/gateway-aliases'
cat > engine.py <<'FILE_EOF'
def transform(state):
    key = state["request"]
    visited = set()
    while key not in state["models"]:
        if key in visited:
            raise ValueError("alias cycle")
        visited.add(key)
        key = state["aliases"][key]
    return {"model": key, "backend": state["models"][key]}
FILE_EOF

