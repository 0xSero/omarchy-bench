#!/bin/bash
set -eu
mkdir -p /logs/verifier
echo 0 > /logs/verifier/reward.txt
if timeout 280 runuser -u omarchy -- env HOME=/home/omarchy bash /tests/check.sh; then
  echo 1 > /logs/verifier/reward.txt
else
  exit 1
fi
