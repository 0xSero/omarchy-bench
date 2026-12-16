#!/usr/bin/env bash
set -euo pipefail
cd /home/omarchy/casework
mkdir -p bin
cat > bin/audit <<'END_FILE'
#!/usr/bin/python3
import json, sys
from pathlib import Path
snapshot = json.loads(Path(sys.argv[1]).read_text())
streams={r["uuid"]:r for r in snapshot["streams"]}
def ancestry(tip):
    chain=[]
    while tip is not None:
        if tip["filesystem"]!=snapshot["filesystem"] or not all(tip[k] for k in ("readonly","complete","verified")):
            return []
        chain.append(tip["uuid"])
        if tip["parent"] is None:
            return chain[::-1]
        parent=streams.get(tip["parent"])
        if parent is None or parent["transid"]>=tip["transid"]:
            return []
        tip=parent
for tip in sorted(streams.values(),key=lambda r:(-r["transid"],r["uuid"])):
    if tip["transid"]<=snapshot["cutoff"]:
        chain=ancestry(tip)
        if chain: break
else:
    chain=[]
print(json.dumps(chain))
END_FILE
chmod 755 bin/audit
