#!/bin/bash
set -eu
cd /home/omarchy/elephant
temp=$(mktemp -d)
trap 'rm -rf "$temp"' EXIT
pkg=./internal/providers/clipboard
# Overlay the verifier sources without changing the checkout.
python3 - "$PWD" "$pkg" "$temp/overlay.json" <<'PYTHON'
import json,sys
from pathlib import Path
src=Path(sys.argv[1])/sys.argv[2]
Path(sys.argv[3]).write_text(json.dumps({"Replace":{str(src/f.name):str(f) for f in Path("/tests").glob("*_test.go")}}))
PYTHON
go test -vet=off -overlay "$temp/overlay.json" -c -o "$temp/check" "$pkg"
for name in TestActivateRemoveDoesNotDeadlock TestEditsPersist TestClearRetainsPinnedImage TestDeleteImageChangesMode; do
  "$temp/check" -test.v -test.timeout=6s -test.run="^${name}$"
done
# Exercise the installed protocol using freshly linked binaries.
mkdir -p "$temp/plugins"
go build -trimpath -o "$temp/elephant" ./cmd/elephant
go build -trimpath -buildmode=plugin -o "$temp/plugins/clipboard.so" "$pkg"
python3 /tests/launcher.py "$temp"
