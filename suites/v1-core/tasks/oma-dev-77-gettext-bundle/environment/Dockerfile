FROM omarchy-sandbox:4.6
USER root
ENTRYPOINT []
SHELL ["/bin/bash", "-o", "pipefail", "-c"]
RUN mkdir -p /var/lib/oma-bench && tar --sort=name --format=gnu --numeric-owner --mtime=@0 -cf - -C /usr/share omarchy | sha256sum > /var/lib/oma-bench/share.sha256
RUN <<'SEED_PROJECT'
set -eu
mkdir -p '/home/omarchy/src/gettext-bundle'
cd '/home/omarchy/src/gettext-bundle'
cat > compile.py <<'FILE_EOF'
from pathlib import Path
import sys

Path(sys.argv[2]).write_bytes(Path(sys.argv[1]).read_bytes())
FILE_EOF
cat > fr.json <<'FILE_EOF'
{"language":"fr","entries":[{"id":"Open","context":"verb","forms":["Ouvrir"]}]}
FILE_EOF

chown -R omarchy:omarchy '/home/omarchy/src/gettext-bundle'
SEED_PROJECT
WORKDIR /home/omarchy
