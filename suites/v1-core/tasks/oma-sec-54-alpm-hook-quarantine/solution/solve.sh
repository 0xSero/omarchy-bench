#!/usr/bin/env bash
set -euo pipefail
cd /home/omarchy/casework
mkdir -p evidence
p=etc/pacman.d/hooks/80-desk-cache.hook
saved=evidence/80-desk-cache.hook.original
if [[ ! -L "$p" ]]; then
    install -m 0600 -- "$p" "$saved"
    ln -sfn -- /dev/null "$p"
fi
python3 - <<'SOLUTION'
import json, hashlib
from pathlib import Path
saved=Path("evidence/80-desk-cache.hook.original")
record=dict(hook="80-desk-cache.hook",effective="masked",evidence_sha256=hashlib.sha256(saved.read_bytes()).hexdigest())
Path("decision.json").write_text(json.dumps(record)+"\n")
SOLUTION
