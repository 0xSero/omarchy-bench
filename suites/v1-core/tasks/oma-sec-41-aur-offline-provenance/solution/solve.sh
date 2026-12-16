#!/usr/bin/env bash
set -euo pipefail
cd /home/omarchy/casework
(cd aur && sha256sum -c ../approval/SHA256SUMS)
digest=$(sha256sum aur/desk-clock.desktop | cut -d' ' -f1)
sed "s/@SHA256@/$digest/g" approval/PKGBUILD > aur/PKGBUILD
cat > review.json <<'END_FILE'
[
  "checksum-bypass",
  "unreviewed-install-script"
]
END_FILE
