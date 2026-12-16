#!/usr/bin/env bash
set -eu
cd /home/omarchy/omapager
git apply "$(dirname -- "$0")/fix.patch"
