#!/usr/bin/env bash
set -euo pipefail
cd /home/omarchy/casework
mkdir -p bin
cat > bin/audit <<'END_FILE'
#!/usr/bin/python3
import json, sys
from pathlib import Path
snapshot = json.loads(Path(sys.argv[1]).read_text())
report={key:[] for key in ("missing","modified_config","modified_payload","unmanaged")}
observed=snapshot["observed"]
known=set()
for f in snapshot["mtree"]:
    path=f["path"]
    known.add(path)
    if path not in observed:
        report["missing"].append(path)
    elif observed[path]!=f["sha256"]:
        key="modified_config" if f["backup"] else "modified_payload"
        report[key].append(path)
report["unmanaged"]=list(observed.keys()-known)
print(json.dumps({key:sorted(paths) for key,paths in report.items()}))
END_FILE
chmod 755 bin/audit
