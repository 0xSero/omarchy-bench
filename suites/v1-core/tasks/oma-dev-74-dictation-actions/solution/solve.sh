#!/usr/bin/env bash
set -euo pipefail
cd '/home/omarchy/src/dictation-actions'
cat > engine.py <<'FILE_EOF'
def transform(records):
    items, current = [], []
    for row in records:
        kind, text = row["type"], row["text"]
        if kind == "command":
            if text == "scratch":
                if current:
                    current.pop()
            elif text in {"next", "finish"}:
                if current:
                    items.append(" ".join(current))
                    current = []
                if text == "finish":
                    break
        elif kind == "literal" or text.casefold() not in {"um", "uh"}:
            current.append(text)
    if current:
        items.append(" ".join(current))
    return {"items": items}
FILE_EOF

