#!/usr/bin/env bash
set -euo pipefail
cd /home/omarchy/casework
mkdir -p bin
cat > bin/trace <<'END_FILE'
#!/usr/bin/python3
import json, sys
from pathlib import Path
root, key = Path(sys.argv[1]), sys.argv[2]
selected = {}
for directory in ("usr/lib/sysctl.d","run/sysctl.d","etc/sysctl.d"):
    for path in (root/directory).glob("*.conf"):
        selected[path.name] = path
answer = None
for name, path in sorted(selected.items()):
    if path.is_symlink() and path.readlink()==Path("/dev/null"):
        continue
    for line, raw in enumerate(path.read_text().splitlines(),1):
        row=raw.strip()
        lhs, sep, rhs=row.partition("=")
        if sep and not row.startswith(("#",";")) and lhs.strip()==key:
            answer=dict(value=rhs.strip(), source=str(path.relative_to(root)), line=line)
print(json.dumps(answer))
END_FILE
chmod 755 bin/trace
