#!/usr/bin/env bash
set -euo pipefail
cd '/home/omarchy/src/decode-metrics'
cat > engine.py <<'FILE_EOF'
from collections import defaultdict
from statistics import median


def transform(rows):
    groups = defaultdict(list)
    for r in rows:
        if (
            r["status"] == "ok"
            and r["start_ms"] <= r["first_ms"] < r["end_ms"]
            and r["tokens"] >= 2
        ):
            groups[r["model"]].append(r)
    result = {}
    for name, samples in groups.items():
        duration = sum(r["end_ms"] - r["first_ms"] for r in samples)
        tokens = sum(r["tokens"] - 1 for r in samples)
        result[name] = {
            "runs": len(samples),
            "ttft_ms": median(r["first_ms"] - r["start_ms"] for r in samples),
            "decode_tps": round(1000 * tokens / duration, 3),
        }
    return result
FILE_EOF

