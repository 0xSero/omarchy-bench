#!/bin/bash
set -euo pipefail
patches=$(cd -- "$(dirname -- "$0")" && pwd)
cd /home/omarchy/omarchy-boot-repo
for change in "$patches"/*.patch; do git apply "$change"; done
