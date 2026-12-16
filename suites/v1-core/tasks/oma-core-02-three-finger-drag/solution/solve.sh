#!/usr/bin/env bash
set -euo pipefail
if (( EUID == 0 )); then
  exec runuser -u omarchy -- bash -s < "$0"
fi
export HOME=/home/omarchy
cd "$HOME"
mkdir -p .config/hypr
cat > .config/hypr/hyprland.lua <<'END_FILE'
dofile("/usr/share/omarchy/default/hypr/bootstrap.lua")
omarchy_default_gestures = false
require("default.hypr.omarchy")
require("hypr.monitors")
require("hypr.input")
require("hypr.bindings")
require("hypr.looknfeel")
require("hypr.autostart")
require("default.hypr.toggles")
END_FILE
mkdir -p .config/hypr
cat > .config/hypr/input.lua <<'END_FILE'
hl.config({ input = { sensitivity = 0.25, touchpad = { drag_3fg = 1, natural_scroll = true } } })
END_FILE
