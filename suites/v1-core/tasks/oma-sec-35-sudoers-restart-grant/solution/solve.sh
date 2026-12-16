#!/usr/bin/env bash
set -euo pipefail
cd /home/omarchy/casework
mkdir -p policy
cat > policy/desk-index <<'END_FILE'
omarchy ALL=(root) NOPASSWD: /usr/bin/systemctl restart desk-index.service
END_FILE
chmod 440 policy/desk-index
