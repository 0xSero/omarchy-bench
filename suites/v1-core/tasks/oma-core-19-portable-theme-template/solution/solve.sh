#!/usr/bin/env bash
set -euo pipefail
if (( EUID == 0 )); then
  exec runuser -u omarchy -- bash -s < "$0"
fi
export HOME=/home/omarchy
cd "$HOME"
mkdir -p .config/omarchy/themed
cat > .config/omarchy/themed/desk-notes.toml.tpl <<'END_FILE'
[editor]
line_numbers = true
[colors]
paper = "{{ background }}"
ink = "{{ foreground }}"
caret = "{{ accent }}"
END_FILE
