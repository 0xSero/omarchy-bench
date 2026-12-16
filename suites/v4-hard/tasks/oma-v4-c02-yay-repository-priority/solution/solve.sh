#!/usr/bin/env bash
set -eu
cd /home/omarchy/yay
git apply --whitespace=nowarn "$(dirname -- "$0")/fix1.patch"
