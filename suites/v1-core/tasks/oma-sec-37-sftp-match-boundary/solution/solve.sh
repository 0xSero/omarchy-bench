#!/usr/bin/env bash
set -euo pipefail
cd /home/omarchy/casework
cat >> ssh/sshd_config <<'MATCH'
Match User dropbox
    ForceCommand internal-sftp
    DisableForwarding yes
    PermitTTY no
MATCH
