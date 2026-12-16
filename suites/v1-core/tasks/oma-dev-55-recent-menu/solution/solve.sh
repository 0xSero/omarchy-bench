#!/usr/bin/env bash
set -euo pipefail
cd '/home/omarchy/.config/omarchy/plugins/workshop.recent-menu'
cat > engine.py <<'FILE_EOF'
def transform(state):
    installed = set(state["installed"])
    ordered = dict.fromkeys([*state["pins"], *reversed(state["launches"])])
    return [app for app in ordered if app in installed][: state["limit"]]
FILE_EOF

