#!/usr/bin/env bash
set -euo pipefail
if (( EUID == 0 )); then
  exec runuser -u omarchy -- bash -s < "$0"
fi
export HOME=/home/omarchy
cd "$HOME"
mkdir -p .config/omarchy/extensions
cat > .config/omarchy/extensions/omarchy-menu.jsonc <<'END_FILE'
{
  "personal": {
    "label": "Personal"
  },
  "personal.calc": {
    "label": "Calculator",
    "action": "omacalc"
  },
  "personal.files": {
    "label": "Work files",
    "action": "folio \"/home/omarchy/Work Files\"",
    "aliases": [
      "workfiles"
    ]
  }
}
END_FILE
