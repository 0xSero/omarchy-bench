#!/usr/bin/env bash
set -euo pipefail
cd '/home/omarchy/src/stream-assembler'
cat > collect.py <<'FILE_EOF'
import json
import sys


def collect(lines):
    text = []
    calls = {}
    for line in lines:
        if not line.startswith("data:"):
            continue
        data = line[5:].strip()
        if data == "[DONE]":
            return {"content": "".join(text), "tools": [calls[i] for i in sorted(calls)]}
        for choice in json.loads(data).get("choices", []):
            if choice["index"] != 0:
                continue
            delta = choice.get("delta", {})
            text.append(delta.get("content") or "")
            for part in delta.get("tool_calls", []):
                call = calls.setdefault(part["index"], {"id": "", "name": "", "arguments": ""})
                if "id" in part:
                    call["id"] = part["id"]
                fn = part.get("function", {})
                for field in ("name", "arguments"):
                    call[field] += fn.get(field, "")
    raise ValueError("stream ended before DONE")


if __name__ == "__main__":
    try:
        print(json.dumps(collect(sys.stdin)))
    except ValueError as error:
        print(error, file=sys.stderr)
        sys.exit(2)
FILE_EOF

