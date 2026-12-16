#!/usr/bin/env bash
set -euo pipefail
if (( EUID == 0 )); then
  exec runuser -u omarchy -- bash -s < "$0"
fi
export HOME=/home/omarchy
cd "$HOME"
ln -sfn "$HOME/.config/omarchy/backgrounds/river/02-blue-hour.png" .local/state/omarchy/current/background
printf '%s\n' "$HOME/.config/omarchy/backgrounds/river/02-blue-hour.png" > .local/state/omarchy/theme-backgrounds/river
