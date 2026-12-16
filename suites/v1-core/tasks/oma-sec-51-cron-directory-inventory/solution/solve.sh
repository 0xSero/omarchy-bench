#!/usr/bin/env bash
set -euo pipefail
cd /home/omarchy/casework
mkdir -p bin
cat > bin/audit <<'END_FILE'
#!/usr/bin/python3
import hashlib, json, re, stat, sys
from pathlib import Path
directory=Path(sys.argv[1])
approved=json.loads(Path(sys.argv[2]).read_text())
eligible={}
for path in directory.iterdir():
    mode=path.lstat().st_mode
    if stat.S_ISREG(mode) and mode & 0o111 and re.fullmatch(r"[A-Za-z0-9_-]+",path.name):
        eligible[path.name]=hashlib.sha256(path.read_bytes()).hexdigest()
print(json.dumps(dict(unknown=sorted(eligible.keys()-approved.keys()),missing=sorted(approved.keys()-eligible.keys()),
                      changed=sorted(k for k in eligible.keys() & approved.keys() if eligible[k]!=approved[k]))))
END_FILE
chmod 755 bin/audit
