FROM omarchy-sandbox:4.6
USER root
ENTRYPOINT []
SHELL ["/bin/bash", "-o", "pipefail", "-c"]
RUN mkdir -p /var/lib/oma-bench && tar --sort=name --format=gnu --numeric-owner --mtime=@0 -cf - -C /usr/share omarchy | sha256sum > /var/lib/oma-bench/share.sha256
RUN <<'SEED_PROJECT'
set -eu
mkdir -p '/home/omarchy/src/plain-range-edit'
cd '/home/omarchy/src/plain-range-edit'
cat > replace.py <<'FILE_EOF'
from pathlib import Path
import sys

p = Path(sys.argv[1])
s = p.read_text()
a, b = map(int, sys.argv[2:4])
p.write_text(s[:a] + sys.argv[4] + s[b:])
FILE_EOF
cat > settings.txt <<'FILE_EOF'
font=mono
size=12
FILE_EOF

chown -R omarchy:omarchy '/home/omarchy/src/plain-range-edit'
SEED_PROJECT
WORKDIR /home/omarchy
