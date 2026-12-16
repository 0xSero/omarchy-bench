#!/usr/bin/env bash
set -euo pipefail
cd /home/omarchy/casework
mkdir -p bin
cat > bin/select-volume <<'END_FILE'
#!/usr/bin/python3
import json, sys
from pathlib import Path
inventory, uuid = sys.argv[1:]
matches = [row for row in json.loads(Path(inventory).read_text()) if row["uuid"] == uuid]
if len(matches) != 1 or not matches[0]["removable"] or not matches[0]["mount"]:
    sys.exit(1)
print(matches[0]["mount"])
END_FILE
chmod 755 bin/select-volume
