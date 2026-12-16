#!/usr/bin/env bash
set -euo pipefail
cd /home/omarchy/casework
mkdir -p bin
cat > bin/audit <<'END_FILE'
#!/usr/bin/python3
import json, sys
from pathlib import Path
snapshot = json.loads(Path(sys.argv[1]).read_text())
upgraded={}
for entry in snapshot["upgrades"]:
    pkg=entry["package"]
    upgraded[pkg]=max(upgraded.get(pkg,entry["time"]),entry["time"])
rows=[]
for proc in snapshot["processes"]:
    if not proc["exe"].endswith(" (deleted)"):
        continue
    path=proc["exe"].removesuffix(" (deleted)")
    owner=snapshot["owners"].get(path)
    explained=owner in upgraded and upgraded[owner]>proc["start"]
    rows.append(dict(pid=proc["pid"],path=path,owner=owner,action="restart-candidate" if explained else "investigate"))
print(json.dumps(sorted(rows,key=lambda r:r["pid"])))
END_FILE
chmod 755 bin/audit
