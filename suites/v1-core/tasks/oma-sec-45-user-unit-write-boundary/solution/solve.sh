#!/usr/bin/env bash
set -euo pipefail
cd /home/omarchy/casework
mkdir -p user/desk-index.service.d
cat > user/desk-index.service.d/50-sandbox.conf <<'END_FILE'
[Service]
NoNewPrivileges=yes
ProtectHome=read-only
ProtectSystem=strict
PrivateTmp=yes
UMask=0077
StateDirectory=desk-index
END_FILE
