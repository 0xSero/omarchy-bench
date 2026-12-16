#!/usr/bin/env bash
set -euo pipefail
if (( EUID == 0 )); then
  exec runuser -u omarchy -- bash -s < "$0"
fi
export HOME=/home/omarchy
cd "$HOME"
mkdir -p .local/share/applications
cat > '.local/share/applications/Field Map.desktop' <<'END_FILE'
[Desktop Entry]
Type=Application
Name=Field Map
Exec=omarchy-launch-webapp "https://maps.example.test/trail/view?mode=sat&layer=paths"
Terminal=false
Icon=field-map
StartupWMClass=chrome-maps.example.test__trail_view-Default
END_FILE
