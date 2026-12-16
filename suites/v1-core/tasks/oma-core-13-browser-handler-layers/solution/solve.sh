#!/usr/bin/env bash
set -euo pipefail
if (( EUID == 0 )); then
  exec runuser -u omarchy -- bash -s < "$0"
fi
export HOME=/home/omarchy
cd "$HOME"
mkdir -p .config
cat > .config/mimeapps.list <<'END_FILE'
[Default Applications]
x-scheme-handler/http=firefox.desktop
x-scheme-handler/https=firefox.desktop
text/html=firefox.desktop
application/pdf=org.pwmt.zathura.desktop
END_FILE
mkdir -p .config
cat > .config/hyprland-mimeapps.list <<'END_FILE'
[Default Applications]
x-scheme-handler/http=omarchy-browser.desktop
x-scheme-handler/https=omarchy-browser.desktop
image/png=omaview.desktop
END_FILE
