#!/usr/bin/env bash
set -eu
cd /home/omarchy/shibumi-shell
git apply "$(dirname -- "$0")/fix.patch"
