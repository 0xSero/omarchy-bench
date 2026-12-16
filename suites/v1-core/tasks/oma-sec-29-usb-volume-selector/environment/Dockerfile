FROM omarchy-sandbox:4.6
USER root
ENTRYPOINT []
SHELL ["/bin/bash", "-o", "pipefail", "-c"]
RUN mkdir -p /opt/fixture-integrity && LC_ALL=C tar --sort=name --numeric-owner -cf - -C /usr/share omarchy | sha256sum > /opt/fixture-integrity/vendor.sha256
RUN <<'SETUP'
set -eu
mkdir -p /home/omarchy/casework
cd /home/omarchy/casework
cat > volumes.json <<'END_FILE'
[
  {
    "uuid": "0A12",
    "label": "Camera",
    "removable": true,
    "mount": "/run/media/omarchy/Camera"
  }
]
END_FILE
mkdir -p bin
cat > bin/select-volume <<'END_FILE'
#!/usr/bin/env bash
set -euo pipefail
jq -r --arg label "$2" '.[] | select(.label==$label) | .mount' "$1"
END_FILE
chmod 755 bin/select-volume
chown -hR omarchy:omarchy /home/omarchy/casework
SETUP
WORKDIR /home/omarchy
