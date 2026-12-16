#!/usr/bin/env bash
set -euo pipefail
if (( EUID == 0 )); then
  exec runuser -u omarchy -- bash -s < "$0"
fi
export HOME=/home/omarchy
cd "$HOME"
mkdir -p .config/hypr
cat > .config/hypr/input.lua <<'END_FILE'
hl.config({ input = { sensitivity = 0.15 } })
o.window([[com\.mitchellh\.ghostty]], { scroll_touchpad = 0.2 })
o.window("(Alacritty|kitty)", { scroll_touchpad = 1.5 })
END_FILE
