#!/usr/bin/env bash
set -euo pipefail
cd /home/omarchy/casework
mkdir -p bin
cat > bin/audit <<'END_FILE'
#!/usr/bin/python3
import json, sys
from pathlib import Path
snapshot = json.loads(Path(sys.argv[1]).read_text())
result=[]
latest={}
for row in snapshot["journal"]:
    key=(row["_BOOT_ID"],row["_PID"])
    time=int(row["__REALTIME_TIMESTAMP"])
    if key not in latest or time>latest[key][0]:
        latest[key]=(time,row["MESSAGE"])
for row in snapshot["cores"]:
    if row["COREDUMP_USER_UNIT"] != snapshot["unit"]:
        continue
    boot,pid=row["_BOOT_ID"],row["COREDUMP_PID"]
    result.append(dict(boot=boot,pid=int(pid),exe=row["COREDUMP_EXE"],signal=row["COREDUMP_SIGNAL_NAME"],
                       last_message=latest.get((boot,pid),(None,None))[1]))
print(json.dumps(sorted(result,key=lambda r:(r["boot"],r["pid"]))))
END_FILE
chmod 755 bin/audit
