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
jq  '.bar.layout |= with_entries(.value |= map(if .id == "omacom.elsewhen" then .id = "omarchy.elsewhen" else . end)) | .plugins -= ["omacom.elsewhen"]' "$config" > "$tmp"
mv "$tmp" "$config"
