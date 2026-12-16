#!/usr/bin/env bash
set -euo pipefail
mkdir -p /logs/verifier
echo 0 > /logs/verifier/reward.txt
runuser -u omarchy -- bash /tests/check.sh
echo 1 > /logs/verifier/reward.txt
