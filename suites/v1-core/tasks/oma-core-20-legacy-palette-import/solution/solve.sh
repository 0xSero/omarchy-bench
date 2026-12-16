#!/usr/bin/env bash
set -euo pipefail
if (( EUID == 0 )); then
  exec runuser -u omarchy -- bash -s < "$0"
fi
export HOME=/home/omarchy
cd "$HOME"
rm -f .config/omarchy/themes/river/colors.toml
omarchy-theme-colors-from-alacritty .config/omarchy/themes/river
