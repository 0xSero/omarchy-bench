FROM omarchy-sandbox:4.6
USER root
ENTRYPOINT []
SHELL ["/bin/bash", "-o", "pipefail", "-c"]
RUN mkdir -p /var/lib/oma-bench && tar --sort=name --format=gnu --numeric-owner --mtime=@0 -cf - -C /usr/share omarchy | sha256sum > /var/lib/oma-bench/share.sha256
RUN <<'SEED_PROJECT'
set -eu
mkdir -p '/home/omarchy/src/release-archive'
cd '/home/omarchy/src/release-archive'
cat > pack.py <<'FILE_EOF'
import sys, tarfile
from pathlib import Path

with tarfile.open(sys.argv[2], "w:gz") as archive:
    archive.add(Path(sys.argv[1]), arcname="plugin")
FILE_EOF
mkdir -p sample
cat > sample/release.json <<'FILE_EOF'
{"files":["manifest.json","Main.qml"]}
FILE_EOF
cat > sample/Main.qml <<'FILE_EOF'
import QtQuick
Item {}
FILE_EOF
cat > sample/manifest.json <<'FILE_EOF'
{"schemaVersion":1,"id":"local.example","name":"Example","version":"1","kinds":["panel"],"entryPoints":{"panel":"Main.qml"}}
FILE_EOF

chown -R omarchy:omarchy '/home/omarchy/src/release-archive'
SEED_PROJECT
WORKDIR /home/omarchy
