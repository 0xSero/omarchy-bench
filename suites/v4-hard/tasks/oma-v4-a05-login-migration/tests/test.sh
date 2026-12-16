#!/bin/bash
set -eu
mkdir -p /logs/verifier
echo 0 > /logs/verifier/reward.txt
cd /tmp
for suite in system-login; do
  runuser -u omarchy -- env HOME=/home/omarchy PATH=/usr/local/bin:/usr/bin:/bin bash "/tests/$suite.sh"
done
echo 1 > /logs/verifier/reward.txt
