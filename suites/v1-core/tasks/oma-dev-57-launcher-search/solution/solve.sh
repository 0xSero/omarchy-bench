#!/usr/bin/env bash
set -euo pipefail
cd '/home/omarchy/.config/omarchy/plugins/workshop.launcher-search'
cat > engine.py <<'FILE_EOF'
def transform(state):
    query = state["query"].strip().casefold()
    rows = []
    for app in state["apps"]:
        if app.get("hidden"):
            continue
        name = app["name"].strip().casefold()
        initials = "".join(word[0] for word in name.split())
        matches = (
            name == query,
            name.startswith(query),
            initials.startswith(query),
            query in name,
        )
        if not query or any(matches):
            rank = 0 if not query else matches.index(True)
            rows.append((rank, name, app["id"]))
    return [row[2] for row in sorted(rows)]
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
        command: ["python3", "/home/omarchy/.config/omarchy/plugins/workshop.launcher-search/tool.py", root.inputFile]
        stdout: StdioCollector {
            onStreamFinished: root.result = JSON.parse(text)
        }
    }
}
FILE_EOF

