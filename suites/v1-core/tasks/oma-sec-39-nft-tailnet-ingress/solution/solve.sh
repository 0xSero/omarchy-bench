#!/usr/bin/env bash
set -euo pipefail
cd /home/omarchy/casework
mkdir -p rules
cat > rules/desk.nft <<'END_FILE'
table inet desk {
    chain input {
        type filter hook input priority 0; policy drop;
        iifname "lo" accept
        ct state established,related accept
        iifname "tailscale0" tcp dport 22 accept
    }
}
END_FILE
