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
jq  '.dock.pinned |= (map(rtrimstr(".desktop") | select(. != "obsolete-app")) | reduce .[] as $id ([]; if index($id) then . else . + [$id] end))' "$config" > "$tmp"
mv "$tmp" "$config"
