#!/usr/bin/env bash
set -euo pipefail
cd /home/omarchy/casework
mkdir -p bin
cat > bin/launch-env <<'END_FILE'
#!/usr/bin/python3
import json, os
safe = []
for entry in os.environ.get("PATH","").split(":") + ["/usr/bin"]:
    if entry in {"/usr/local/bin", "/usr/bin", "/bin"} and entry not in safe:
        safe.append(entry)
print(json.dumps({"PATH": ":".join(safe), "DISPLAY": os.environ.get("DISPLAY", "")}))
END_FILE
chmod 755 bin/launch-env
