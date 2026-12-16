FROM omarchy-sandbox:4.6
USER root
ENTRYPOINT []
SHELL ["/bin/bash", "-o", "pipefail", "-c"]
RUN mkdir -p /var/lib/oma-bench && tar --sort=name --format=gnu --numeric-owner --mtime=@0 -cf - -C /usr/share omarchy | sha256sum > /var/lib/oma-bench/share.sha256
RUN <<'SEED_PROJECT'
set -eu
mkdir -p '/home/omarchy/src/notebook-links'
cd '/home/omarchy/src/notebook-links'
cat > audit.py <<'FILE_EOF'
import json, sys
from pathlib import Path

print(json.dumps([p.name for p in Path(sys.argv[1]).glob("*.md")]))
FILE_EOF
mkdir -p notes
cat > notes/start.md <<'FILE_EOF'
# Welcome
[Draft](draft%20one.md#todo)
FILE_EOF

chown -R omarchy:omarchy '/home/omarchy/src/notebook-links'
SEED_PROJECT
WORKDIR /home/omarchy
