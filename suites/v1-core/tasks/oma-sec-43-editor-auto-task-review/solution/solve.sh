#!/usr/bin/env bash
set -euo pipefail
cd /home/omarchy/casework
python3 - <<'SOLUTION'
import json
from pathlib import Path
p=Path("project/.vscode/tasks.json")
cfg=json.loads(p.read_text())
found=[]
for task in cfg["tasks"]:
    opts=task.get("runOptions",{})
    if opts.get("runOn")=="folderOpen":
        found.append(task["label"])
        del opts["runOn"]
p.write_text(json.dumps(cfg,indent=2)+"\n")
Path("intake.json").write_text(json.dumps({"automatic_before":found,"decision":"manual-review"})+"\n")
SOLUTION
