#!/usr/bin/env bash
set -euo pipefail
cd '/home/omarchy/src/locale-fallback'
cat > engine.py <<'FILE_EOF'
import re


def transform(state):
    tag = re.split(r"[.@]", state["locale"])[0].replace("_", "-")
    lang, separator, region = tag.partition("-")
    lang = lang.lower()
    tags = dict.fromkeys([lang + separator + region.upper(), lang, "en"])
    catalogs = [state["catalogs"].get(t, {}) for t in tags]
    return [next((cat[key] for cat in catalogs if key in cat), key) for key in state["keys"]]
FILE_EOF

