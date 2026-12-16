#!/usr/bin/env bash
set -eu
mkdir -p /logs/verifier
echo 0 > /logs/verifier/reward.txt
cd /home/omarchy/arch-install-scripts
export PYTHONDONTWRITEBYTECODE=1 PYTEST_DISABLE_PLUGIN_AUTOLOAD=1
timeout 420 bash /tests/check.sh
echo 1 > /logs/verifier/reward.txt
