FROM omarchy-sandbox:4.6
USER root
ENTRYPOINT []
SHELL ["/bin/bash", "-o", "pipefail", "-c"]
RUN mkdir -p /var/lib/oma-bench && tar --sort=name --format=gnu --numeric-owner --mtime=@0 -cf - -C /usr/share omarchy | sha256sum > /var/lib/oma-bench/share.sha256
RUN <<'SEED_PROJECT'
set -eu
mkdir -p '/home/omarchy/src/media-playlist'
cd '/home/omarchy/src/media-playlist'
cat > playlist.py <<'FILE_EOF'
import json, sys
from pathlib import Path

print(json.dumps(Path(sys.argv[1]).read_text().splitlines()))
FILE_EOF
cat > demo.m3u8 <<'FILE_EOF'
#EXTM3U
clips/demo recording.webm
FILE_EOF

chown -R omarchy:omarchy '/home/omarchy/src/media-playlist'
SEED_PROJECT
WORKDIR /home/omarchy
