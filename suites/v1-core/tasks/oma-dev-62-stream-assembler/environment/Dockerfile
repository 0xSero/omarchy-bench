FROM omarchy-sandbox:4.6
USER root
ENTRYPOINT []
SHELL ["/bin/bash", "-o", "pipefail", "-c"]
RUN mkdir -p /var/lib/oma-bench && tar --sort=name --format=gnu --numeric-owner --mtime=@0 -cf - -C /usr/share omarchy | sha256sum > /var/lib/oma-bench/share.sha256
RUN <<'SEED_PROJECT'
set -eu
mkdir -p '/home/omarchy/src/stream-assembler'
cd '/home/omarchy/src/stream-assembler'
cat > collect.py <<'FILE_EOF'
import json, sys

for line in sys.stdin:
    if line.startswith("data: ") and "[DONE]" not in line:
        print(json.loads(line[6:]).get("choices", []))
FILE_EOF
cat > capture.sse <<'FILE_EOF'
: heartbeat

data: {"choices":[{"index":0,"delta":{"content":"hi"}}]}

data: [DONE]
FILE_EOF

chown -R omarchy:omarchy '/home/omarchy/src/stream-assembler'
SEED_PROJECT
WORKDIR /home/omarchy
