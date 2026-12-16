#!/usr/bin/env bash
set -euo pipefail
cd '/home/omarchy/src/notebook-links'
cat > audit.py <<'FILE_EOF'
import json
from pathlib import Path
import re
import sys
from urllib.parse import unquote


def audit(root):
    root = root.resolve()
    result = []
    for doc in sorted(root.rglob("*.md"), key=lambda p: p.relative_to(root).as_posix()):
        fenced = False
        for line_no, line in enumerate(doc.read_text().splitlines(), 1):
            if line.startswith("```"):
                fenced = not fenced
                continue
            if fenced:
                continue
            for match in re.finditer(r"(?<!!)\[[^\]]*\]\(([^\s()]+)\)", line):
                target = match[1]
                if target.startswith(("/", "#")) or re.match(r"[a-zA-Z][a-zA-Z0-9+.-]*:", target):
                    continue
                path = (doc.parent / unquote(re.split(r"[?#]", target, 1)[0])).resolve()
                if not path.is_relative_to(root) or not path.is_file():
                    result.append(
                        {
                            "source": doc.relative_to(root).as_posix(),
                            "line": line_no,
                            "target": target,
                        }
                    )
    return result


print(json.dumps(audit(Path(sys.argv[1]))))
FILE_EOF

