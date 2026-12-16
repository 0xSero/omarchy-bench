#!/usr/bin/env bash
set -euo pipefail
cd '/home/omarchy/src/compose-profile-plan'
cat > engine.py <<'FILE_EOF'
def transform(config):
    profiles = set(config["profiles"])
    selected = {
        name: set(service.get("depends_on", []))
        for name, service in config["services"].items()
        if not service.get("profiles") or profiles.intersection(service["profiles"])
    }
    for name in selected:
        for port in config["services"][name].get("ports", []):
            if not isinstance(port, dict) or port.get("host_ip") not in {"127.0.0.1", "::1"}:
                raise ValueError(f"{name}: published port requires loopback binding")
    plan = []
    while selected:
        ready = [name for name, deps in selected.items() if not deps]
        if not ready:
            raise ValueError("unsatisfied dependencies")
        name = min(ready)
        plan.append(name)
        del selected[name]
        for deps in selected.values():
            deps.discard(name)
    return plan
FILE_EOF

