#!/usr/bin/env bash
set -euo pipefail
cd /home/omarchy/casework
mkdir -p bin
cat > bin/audit <<'END_FILE'
#!/usr/bin/python3
import json, sys
from pathlib import Path
snapshot = json.loads(Path(sys.argv[1]).read_text())
acl=snapshot["acl"]
mode=int(snapshot["socket"]["mode"],8)
gid=snapshot["socket"]["gid"]
result=[]
for u in snapshot["users"]:
    name=u["name"]
    if name==snapshot["root_user"]:
        continue
    if name in acl["users"]:
        allowed="w" in acl["users"][name] and "w" in acl["mask"]
    elif gid==u["primary_gid"] or gid in u["supplementary"]:
        allowed=bool(mode & 0o020) and "w" in acl["mask"]
    else:
        allowed=bool(mode & 0o002)
    if allowed:
        result.append(name)
print(json.dumps(sorted(result)))
END_FILE
chmod 755 bin/audit
