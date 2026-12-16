FROM omarchy-sandbox:4.6
USER root
ENTRYPOINT []
SHELL ["/bin/bash", "-o", "pipefail", "-c"]
RUN mkdir -p /var/lib/oma-bench && tar --sort=name --format=gnu --numeric-owner --mtime=@0 -cf - -C /usr/share omarchy | sha256sum > /var/lib/oma-bench/share.sha256
RUN <<'SEED_PROJECT'
set -eu
mkdir -p '/home/omarchy/.config/omarchy/plugins/workshop.battery-tray'
cd '/home/omarchy/.config/omarchy/plugins/workshop.battery-tray'
cat > engine.py <<'FILE_EOF'
def transform(packs):
    values = [p.get("capacity", 0) for p in packs]
    return {"percent": sum(values) // max(len(values), 1)}
FILE_EOF
cat > tool.py <<'FILE_EOF'
import json
from pathlib import Path
import sys

from engine import transform


def main():
    payload = json.loads(Path(sys.argv[1]).read_text() if sys.argv[1:] else sys.stdin.read())
    try:
        result = transform(payload)
    except (ValueError, KeyError) as error:
        print(error, file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
FILE_EOF
cat > example.json <<'FILE_EOF'
[
  {
    "type": "Battery",
    "present": 1,
    "energy_now": 10,
    "energy_full": 20
  },
  {
    "type": "Battery",
    "present": 1,
    "charge_now": 1,
    "charge_full": 8,
    "voltage_min_design": 5000000
  }
]
FILE_EOF
cat > manifest.json <<'FILE_EOF'
{
  "schemaVersion": 1,
  "id": "workshop.battery-tray",
  "name": "Battery Tray",
  "version": "1.0.0",
  "kinds": [
    "bar-widget"
  ],
  "entryPoints": {
    "barWidget": "Main.qml"
  },
  "barWidget": {
    "defaultSection": "center-right"
  }
}
FILE_EOF
cat > Main.qml <<'FILE_EOF'
import QtQuick
import Quickshell.Io

Item {
    id: root
    property string inputFile: ""
    property var result: null
    function refresh() { worker.running = true }
    Process {
        id: worker
        command: ["python3", "/home/omarchy/.config/omarchy/plugins/workshop.battery-tray/tool.py", root.inputFile]
        stdout: StdioCollector {
            onStreamFinished: root.result = JSON.parse(text)
        }
    }
}
FILE_EOF

chown -R omarchy:omarchy '/home/omarchy/.config/omarchy/plugins/workshop.battery-tray'
SEED_PROJECT
WORKDIR /home/omarchy
