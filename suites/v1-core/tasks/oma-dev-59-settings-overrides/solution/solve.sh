#!/usr/bin/env bash
set -euo pipefail
cd '/home/omarchy/.config/omarchy/plugins/workshop.settings-overrides'
cat > engine.py <<'FILE_EOF'
from decimal import Decimal


def fingerprint(value):
    if isinstance(value, bool):
        return ("boolean", value)
    if isinstance(value, (int, float)):
        return ("number", Decimal(str(value)))
    if isinstance(value, list):
        return ("array", tuple(map(fingerprint, value)))
    if isinstance(value, dict):
        return ("object", tuple(sorted((k, fingerprint(v)) for k, v in value.items())))
    return ("scalar", value)


def difference(defaults, current):
    result = {}
    for key, value in current.items():
        if key not in defaults:
            result[key] = value
        elif isinstance(value, dict) and isinstance(defaults[key], dict):
            nested = difference(defaults[key], value)
            if nested:
                result[key] = nested
        elif fingerprint(value) != fingerprint(defaults[key]):
            result[key] = value
    return result


def transform(state):
    return difference(state["defaults"], state["current"])
FILE_EOF

