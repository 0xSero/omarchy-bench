#!/bin/bash
set -eu
cd /home/omarchy/elephant
temp=$(mktemp -d)
trap 'rm -rf "$temp"' EXIT
pkg=./internal/providers/desktopapplications
# Overlay the verifier sources without changing the checkout.
python3 - "$PWD" "$pkg" "$temp/overlay.json" <<'PYTHON'
import json,sys
from pathlib import Path
src=Path(sys.argv[1])/sys.argv[2]
Path(sys.argv[3]).write_text(json.dumps({"Replace":{str(src/f.name):str(f) for f in Path("/tests").glob("*_test.go")}}))
PYTHON
go test -vet=off -overlay "$temp/overlay.json" -c -o "$temp/check" "$pkg"
export XDG_CONFIG_HOME="$temp/config" XDG_DATA_HOME="$temp/data" XDG_CONFIG_DIRS="$temp/system-config" XDG_DATA_DIRS="$temp/shared-data"
mkdir -p "$XDG_CONFIG_HOME/elephant" "$XDG_DATA_HOME/applications"
printf 'wm_integration = true
' > "$XDG_CONFIG_HOME/elephant/desktopapplications.toml"
for identity in Omarchy:Hyprland niri:Example Hyprland; do
  XDG_CURRENT_DESKTOP="$identity" "$temp/check" -test.v -test.timeout=10s -test.run='^TestSession'
done
# Exercise the installed protocol using freshly linked binaries.
mkdir -p "$temp/plugins"
go build -trimpath -o "$temp/elephant" ./cmd/elephant
go build -trimpath -buildmode=plugin -o "$temp/plugins/desktopapplications.so" "$pkg"
python3 /tests/launcher.py "$temp"
