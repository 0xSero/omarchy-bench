#!/usr/bin/env bash
set -euo pipefail
cd /home/omarchy/casework
mkdir -p bin
cat > bin/audit <<'END_FILE'
#!/usr/bin/python3
import json, sys
from pathlib import Path
snapshot = json.loads(Path(sys.argv[1]).read_text())
packages={p["name"]:p for p in snapshot["packages"]}
pending=list(snapshot["keep"])+[name for name,p in packages.items() if p["reason"]=="explicit"]
reachable=set()
while pending:
    name=pending.pop()
    if name not in reachable:
        reachable.add(name)
        pending.extend(packages[name]["depends"])
print(json.dumps(sorted(packages.keys()-reachable)))
END_FILE
chmod 755 bin/audit
