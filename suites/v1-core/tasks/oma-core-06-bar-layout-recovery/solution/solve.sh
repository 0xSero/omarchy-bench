#!/usr/bin/env bash
set -euo pipefail
if (( EUID == 0 )); then
  exec runuser -u omarchy -- bash -s < "$0"
fi
export HOME=/home/omarchy
cd "$HOME"
config=.config/omarchy/shell.json
tmp=$(mktemp "$config.XXXXXX")
trap 'rm -f "$tmp"' EXIT
jq --slurpfile saved Recovery/before-refresh.json '.bar.layout.right as $current | .bar.layout = $saved[0].bar.layout | .bar.layout.right += [$current[] | select(.id == "omarchy.power")]' "$config" > "$tmp"
mv "$tmp" "$config"
