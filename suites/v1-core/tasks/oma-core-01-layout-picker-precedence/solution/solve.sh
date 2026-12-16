#!/usr/bin/env bash
set -euo pipefail
if (( EUID == 0 )); then
  exec runuser -u omarchy -- bash -s < "$0"
fi
export HOME=/home/omarchy
cd "$HOME"
mkdir -p .config/omarchy
cat > .config/omarchy/keyboard-layouts <<'END_FILE'
XKBLAYOUT=us,de
XKBVARIANT=dvorak,
END_FILE
mkdir -p .config/hypr
cat > .config/hypr/input.lua <<'END_FILE'
hl.config({ input = { repeat_rate = 35, repeat_delay = 220 } })
END_FILE
