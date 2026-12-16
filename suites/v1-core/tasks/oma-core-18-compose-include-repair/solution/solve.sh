#!/usr/bin/env bash
set -euo pipefail
if (( EUID == 0 )); then
  exec runuser -u omarchy -- bash -s < "$0"
fi
export HOME=/home/omarchy
cd "$HOME"
mkdir -p .
cat > .XCompose <<'END_FILE'
include "/usr/share/omarchy/default/xcompose"
<Multi_key> <p> <j> : "项目"
END_FILE
