#!/usr/bin/env bash
set -euo pipefail
if (( EUID == 0 )); then
  exec runuser -u omarchy -- bash -s < "$0"
fi
export HOME=/home/omarchy
cd "$HOME"
rm -f .local/state/omarchy/workspace-layouts/2.lua
mkdir -p .local/state/omarchy/workspace-layouts
cat > .local/state/omarchy/workspace-layouts/4.lua <<'END_FILE'
o.workspace_mode({ workspace = "4", mode = "scrolling" })
END_FILE
mkdir -p .local/state/omarchy/workspace-layouts
cat > .local/state/omarchy/workspace-layouts/7.lua <<'END_FILE'
o.workspace_mode({ workspace = "7", mode = "floating" })
END_FILE
