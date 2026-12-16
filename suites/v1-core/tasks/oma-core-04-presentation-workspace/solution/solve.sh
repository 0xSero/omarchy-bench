#!/usr/bin/env bash
set -euo pipefail
if (( EUID == 0 )); then
  exec runuser -u omarchy -- bash -s < "$0"
fi
export HOME=/home/omarchy
cd "$HOME"
mkdir -p .config/hypr
cat > .config/hypr/looknfeel.lua <<'END_FILE'
hl.config({
  general = { gaps_in = 0, gaps_out = 0, layout = "scrolling", border_size = 1 },
  decoration = { rounding = 6 }, animations = { enabled = false },
})
END_FILE
