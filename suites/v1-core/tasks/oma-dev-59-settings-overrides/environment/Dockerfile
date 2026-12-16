FROM omarchy-sandbox:4.6
USER root
ENTRYPOINT []
SHELL ["/bin/bash", "-o", "pipefail", "-c"]
RUN mkdir -p /var/lib/oma-bench && tar --sort=name --format=gnu --numeric-owner --mtime=@0 -cf - -C /usr/share omarchy | sha256sum > /var/lib/oma-bench/share.sha256
RUN <<'SEED_PROJECT'
set -eu
mkdir -p '/home/omarchy/.config/omarchy/plugins/workshop.settings-overrides'
cd '/home/omarchy/.config/omarchy/plugins/workshop.settings-overrides'
cat > engine.py <<'FILE_EOF'
def transform(state):
    return {k: v for k, v in state["current"].items() if state["defaults"].get(k) != v}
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
{
  "defaults": {
    "bar": {
      "font": "Noto",
      "size": 14
    },
    "x": 0
  },
  "current": {
    "bar": {
      "size": 16,
      "font": "Noto"
    },
    "x": false,
    "new": null
  }
}
FILE_EOF
cat > manifest.json <<'FILE_EOF'
{
  "schemaVersion": 1,
  "id": "workshop.settings-overrides",
  "name": "Settings Overrides",
  "version": "1.0.0",
  "kinds": [
    "panel"
  ],
  "entryPoints": {
    "panel": "Main.qml"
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
        command: ["python3", "/home/omarchy/.config/omarchy/plugins/workshop.settings-overrides/tool.py", root.inputFile]
        stdout: StdioCollector {
            onStreamFinished: root.result = JSON.parse(text)
        }
    }
}
FILE_EOF

chown -R omarchy:omarchy '/home/omarchy/.config/omarchy/plugins/workshop.settings-overrides'
SEED_PROJECT
WORKDIR /home/omarchy
