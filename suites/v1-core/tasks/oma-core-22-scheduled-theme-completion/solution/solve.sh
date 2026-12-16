#!/usr/bin/env bash
set -euo pipefail
if (( EUID == 0 )); then
  exec runuser -u omarchy -- bash -s < "$0"
fi
export HOME=/home/omarchy
cd "$HOME"
mkdir -p .config/systemd/user
cat > .config/systemd/user/evening-palette.service <<'END_FILE'
[Unit]
Description=Apply the evening palette

[Service]
Type=oneshot
Environment=OMARCHY_THEME_WAIT=1
ExecStart=/usr/bin/omarchy-theme-set tokyo-night
END_FILE
mkdir -p .config/systemd/user
cat > .config/systemd/user/evening-palette.timer <<'END_FILE'
[Unit]
Description=Schedule evening palette

[Timer]
OnCalendar=*-*-* 19:45:00
Persistent=true
Unit=evening-palette.service

[Install]
WantedBy=timers.target
END_FILE
