#!/usr/bin/env bash
set -euo pipefail
cd '/home/omarchy/src/hex-captions'
cat > captions.py <<'FILE_EOF'
import json
import sys


def stamp(ms):
    seconds, fraction = divmod(ms, 1000)
    minutes, s = divmod(seconds, 60)
    h, m = divmod(minutes, 60)
    return f"{h:02}:{m:02}:{s:02},{fraction:03}"


def render(rows):
    cues, last = [], 0
    for row in sorted(rows, key=lambda row: max(0, row["start_ms"])):
        text = " ".join(row["text"].split())
        start, end = max(last, row["start_ms"]), row["end_ms"]
        if text and end > start:
            cues.append(f"{len(cues) + 1}\n{stamp(start)} --> {stamp(end)}\n{text}")
            last = end
    return "\n\n".join(cues) + ("\n" if cues else "")


sys.stdout.write(render(json.load(sys.stdin)))
FILE_EOF

