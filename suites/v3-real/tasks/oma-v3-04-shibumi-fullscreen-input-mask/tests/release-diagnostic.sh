#!/usr/bin/env bash
# The complete release gate pins a Quickshell package as well as a release
# payload identity. Preserve its own result independently of the feature score.
set -eu
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
cp -a --reflink=auto /home/omarchy/shibumi-shell/. "$work/"
tar -xzf /tests/upstream/release-tests.tgz -C "$work"
tar -xzf /tests/upstream/release-contracts.tgz -C "$work"
chown -R omarchy:omarchy "$work"
log=/logs/verifier/upstream-release.log
if runuser -u omarchy -- bash "$work/tests/contract-regression.sh" >"$log" 2>&1; then
  echo 'Full upstream release contract passed.'
elif grep -Fxq 'Shibumi baseline error: Quickshell package identity drift: expected quickshell 0.3.2.r7.g2b4501a-15, got quickshell 0.3.2-1' "$log"; then
  cat "$log"
else
  cat "$log"
  exit 1
fi
