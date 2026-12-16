#!/usr/bin/env bash
set -euo pipefail
cd '/home/omarchy/.config/omarchy/plugins/workshop.battery-tray'
cat > engine.py <<'FILE_EOF'
from fractions import Fraction


def transform(packs):
    now = full = Fraction(0)
    for pack in packs:
        if pack.get("type") != "Battery" or pack.get("present") != 1:
            continue
        if {"energy_now", "energy_full"} <= pack.keys():
            used, size = pack["energy_now"], pack["energy_full"]
        elif {"charge_now", "charge_full", "voltage_min_design"} <= pack.keys():
            scale = Fraction(pack["voltage_min_design"], 1_000_000)
            used, size = pack["charge_now"] * scale, pack["charge_full"] * scale
        else:
            continue
        if size > 0:
            now += used
            full += size
    return {"percent": max(0, min(100, 100 * now // full)) if full else None}
FILE_EOF
cat > manifest.json <<'FILE_EOF'
{
  "schemaVersion": 1,
  "id": "workshop.battery-tray",
  "name": "Battery Tray",
  "version": "1.0.0",
  "kinds": [
    "bar-widget"
  ],
  "entryPoints": {
    "barWidget": "Main.qml"
  },
  "barWidget": {
    "defaultSection": "tray"
  }
}
FILE_EOF

