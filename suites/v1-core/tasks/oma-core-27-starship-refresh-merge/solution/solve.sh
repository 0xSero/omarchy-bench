#!/usr/bin/env bash
set -euo pipefail
if (( EUID == 0 )); then
  exec runuser -u omarchy -- bash -s < "$0"
fi
export HOME=/home/omarchy
cd "$HOME"
snapshots=Recovery/starship
target=.config/starship.toml
tmp=$(mktemp "$target.XXXXXX")
trap 'rm -f "$tmp"' EXIT
git merge-file --ours -p "$snapshots/personal.toml" "$snapshots/base.toml" "$snapshots/refresh.toml" > "$tmp"
python3 -c 'import sys, tomllib; tomllib.load(open(sys.argv[1], "rb"))' "$tmp"
mv "$tmp" "$target"
