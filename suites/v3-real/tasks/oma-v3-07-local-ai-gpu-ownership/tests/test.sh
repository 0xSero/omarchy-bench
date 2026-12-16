#!/usr/bin/env bash
set -u
mkdir -p /logs/verifier
echo 0 > /logs/verifier/reward.txt
if python3 /tests/integrity.py && runuser -u omarchy -- env HOME=/home/omarchy bash /tests/check.sh && python3 /tests/integrity.py; then
  echo 1 > /logs/verifier/reward.txt
fi
