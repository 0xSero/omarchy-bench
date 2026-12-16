#!/usr/bin/env bash
set -eu
cd /home/omarchy/omarchy-sandbox-ctl
git apply "$(dirname -- "$0")/fix.patch"
