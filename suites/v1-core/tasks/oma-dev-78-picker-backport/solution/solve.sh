#!/usr/bin/env bash
set -euo pipefail
cd '/home/omarchy/src/picker-backport'

export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=safe.directory GIT_CONFIG_VALUE_0="$PWD"
if ! git cherry-pick -x upstream-json; then
    git rev-parse --verify CHERRY_PICK_HEAD >/dev/null
    cat > picker.py <<'PICKER'
import json


def export(names):
    visible = sorted((n for n in names if not n.startswith(".")), key=str.casefold)
    return json.dumps([{"name": n} for n in visible], ensure_ascii=False)
PICKER
    git add picker.py
    GIT_EDITOR=true git cherry-pick --continue
fi
