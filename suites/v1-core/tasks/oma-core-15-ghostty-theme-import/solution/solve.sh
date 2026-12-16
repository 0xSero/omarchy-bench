#!/usr/bin/env bash
set -euo pipefail
if (( EUID == 0 )); then
  exec runuser -u omarchy -- bash -s < "$0"
fi
export HOME=/home/omarchy
cd "$HOME"
mkdir -p .config/ghostty
cat > .config/ghostty/config <<'END_FILE'
config-file = ?"~/.local/state/omarchy/current/theme/ghostty.conf"
font-family = "Iosevka"
font-size = 13
shell-integration-features = no-cursor,ssh-env
keybind = ctrl+insert=copy_to_clipboard
END_FILE
