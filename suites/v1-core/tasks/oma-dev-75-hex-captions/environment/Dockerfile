FROM omarchy-sandbox:4.6
USER root
ENTRYPOINT []
SHELL ["/bin/bash", "-o", "pipefail", "-c"]
RUN mkdir -p /var/lib/oma-bench && tar --sort=name --format=gnu --numeric-owner --mtime=@0 -cf - -C /usr/share omarchy | sha256sum > /var/lib/oma-bench/share.sha256
RUN <<'SEED_PROJECT'
set -eu
mkdir -p '/home/omarchy/src/hex-captions'
cd '/home/omarchy/src/hex-captions'
cat > captions.py <<'FILE_EOF'
import json, sys

for row in json.load(sys.stdin):
    print(row["text"])
FILE_EOF
cat > clip.json <<'FILE_EOF'
[{"start_ms":-10,"end_ms":580,"text":" Opening notes "}]
FILE_EOF

chown -R omarchy:omarchy '/home/omarchy/src/hex-captions'
SEED_PROJECT
WORKDIR /home/omarchy
