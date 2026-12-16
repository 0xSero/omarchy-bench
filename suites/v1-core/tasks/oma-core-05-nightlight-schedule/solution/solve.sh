#!/usr/bin/env bash
set -euo pipefail
if (( EUID == 0 )); then
  exec runuser -u omarchy -- bash -s < "$0"
fi
export HOME=/home/omarchy
cd "$HOME"
mkdir -p .config/hypr
cat > .config/hypr/hyprsunset.conf <<'END_FILE'
profile {
    time = 06:30
    identity = true
}
profile {
    time = 21:15
    temperature = 3800
}
END_FILE
mkdir -p .config/hypr
cat > .config/hypr/autostart.lua <<'END_FILE'
o.launch_on_start("clipboard-sync")
o.launch_on_start("hyprsunset")
END_FILE
