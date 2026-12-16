#!/usr/bin/env bash
set -euo pipefail
cd /home/omarchy/casework
mkdir -p user
cat > user/desk-audit.timer <<'END_FILE'
[Unit]
Description=Wake the deferred state audit

[Timer]
OnCalendar=*-*-* 03:15:00 UTC
Persistent=true
RandomizedDelaySec=300
Unit=desk-audit.service

[Install]
WantedBy=timers.target
END_FILE
rm -f -- user/timers.target.wants/desk-audit.service
ln -sfn ../desk-audit.timer user/timers.target.wants/desk-audit.timer
