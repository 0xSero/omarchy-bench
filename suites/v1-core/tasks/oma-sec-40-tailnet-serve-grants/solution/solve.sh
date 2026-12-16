#!/usr/bin/env bash
set -euo pipefail
cd /home/omarchy/casework
python3 - <<'SOLUTION'
import json
from pathlib import Path
serve=Path("net/serve.json")
cfg=json.loads(serve.read_text())
cfg.pop("AllowFunnel",None)
serve.write_text(json.dumps(cfg,indent=2)+"\n")
policy=Path("net/policy.json")
cfg=json.loads(policy.read_text())
for grant in cfg["grants"]:
    if grant["dst"]==["tag:desk"]:
        grant.update(src=["group:desk"],ip=["tcp:443"])
policy.write_text(json.dumps(cfg,indent=2)+"\n")
SOLUTION
