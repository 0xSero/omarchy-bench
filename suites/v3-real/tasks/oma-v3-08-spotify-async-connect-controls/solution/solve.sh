#!/usr/bin/env bash
set -euo pipefail
cd /home/omarchy/omarchy-spotify
git apply "$(dirname "$(realpath "${BASH_SOURCE[0]}")")/repair.patch"
