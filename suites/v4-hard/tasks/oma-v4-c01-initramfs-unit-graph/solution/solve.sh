#!/usr/bin/env bash
set -eu
cd /home/omarchy/mkinitcpio
git apply --whitespace=nowarn "$(dirname -- "$0")/fix1.patch"
git apply --whitespace=nowarn "$(dirname -- "$0")/fix2.patch"
