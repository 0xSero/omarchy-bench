FROM omarchy-sandbox:4.6
USER root
ENTRYPOINT []
SHELL ["/bin/bash", "-o", "pipefail", "-c"]
RUN mkdir -p /var/lib/oma-bench && tar --sort=name --format=gnu --numeric-owner --mtime=@0 -cf - -C /usr/share omarchy | sha256sum > /var/lib/oma-bench/share.sha256
RUN <<'SEED_PROJECT'
set -eu
mkdir -p '/home/omarchy/src/gguf-shard-plan'
cd '/home/omarchy/src/gguf-shard-plan'
cat > inspect_set.py <<'FILE_EOF'
import json, sys
from pathlib import Path

files = sorted(Path(sys.argv[1]).glob("*.gguf"))
print(json.dumps({"entry": files[0].name, "shards": len(files)}))
FILE_EOF
cat > install.json <<'FILE_EOF'
{"format":"GGUF","split":true,"version":3}
FILE_EOF

chown -R omarchy:omarchy '/home/omarchy/src/gguf-shard-plan'
SEED_PROJECT
WORKDIR /home/omarchy
