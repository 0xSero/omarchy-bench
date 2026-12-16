#!/usr/bin/env bash
set -euo pipefail
cd '/home/omarchy/.config/omarchy/plugins/workshop.notification-replay'
cat > engine.py <<'FILE_EOF'
def transform(events):
    active = {}
    for event in events:
        if event["op"] == "clear":
            active.clear()
            continue
        key = (event["app"], event["id"])
        active.pop(key, None)
        if event["op"] == "notify":
            active.pop((event["app"], event.get("replaces")), None)
            active[key] = {k: event[k] for k in ("app", "id", "body")}
    return list(reversed(active.values()))
FILE_EOF

