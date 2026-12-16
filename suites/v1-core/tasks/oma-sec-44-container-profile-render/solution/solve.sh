#!/usr/bin/env bash
set -euo pipefail
cd /home/omarchy/casework
mkdir -p bin
cat > bin/render <<'END_FILE'
#!/usr/bin/python3
import json, re, sys
from pathlib import Path
lock=json.loads(Path(sys.argv[1]).read_text())
digest=lock["digests"].get(sys.argv[2],"")
if not isinstance(digest,str) or not re.fullmatch("sha256:[0-9a-f]{64}",digest):
    sys.exit(65)
print(json.dumps(["docker","run","--rm","--read-only","--cap-drop=ALL","--security-opt=no-new-privileges",
                  "--publish","127.0.0.1:7080:8080",lock["repository"]+"@"+digest]))
END_FILE
chmod 755 bin/render
