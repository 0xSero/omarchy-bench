FROM omarchy-sandbox:4.6
USER root
ENTRYPOINT []
SHELL ["/bin/bash", "-o", "pipefail", "-c"]
RUN mkdir -p /var/lib/oma-bench && tar --sort=name --format=gnu --numeric-owner --mtime=@0 -cf - -C /usr/share omarchy | sha256sum > /var/lib/oma-bench/share.sha256
RUN <<'SEED_PROJECT'
set -eu
mkdir -p '/home/omarchy/src/folio-listing'
cd '/home/omarchy/src/folio-listing'
cat > listing.py <<'FILE_EOF'
import json, sys
from pathlib import Path

print(json.dumps(sorted(p.name for p in Path(sys.argv[1]).iterdir())))
FILE_EOF
cat > picker.json <<'FILE_EOF'
{"sort":"natural","directoriesFirst":true}
FILE_EOF

chown -R omarchy:omarchy '/home/omarchy/src/folio-listing'
SEED_PROJECT
WORKDIR /home/omarchy
