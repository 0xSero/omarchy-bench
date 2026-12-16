FROM omarchy-sandbox:4.6
USER root
ENTRYPOINT []
SHELL ["/bin/bash", "-o", "pipefail", "-c"]
RUN mkdir -p /opt/fixture-integrity && LC_ALL=C tar --sort=name --numeric-owner -cf - -C /usr/share omarchy | sha256sum > /opt/fixture-integrity/vendor.sha256
RUN <<'SETUP'
set -eu
mkdir -p /home/omarchy/casework
cd /home/omarchy/casework
cat > images.lock.json <<'END_FILE'
{
  "repository": "desk.example.test/status",
  "digests": {
    "amd64": "sha256:8a8a8a8a8a8a8a8a8a8a8a8a8a8a8a8a8a8a8a8a8a8a8a8a8a8a8a8a8a8a8a8a",
    "arm64": "sha256:abababababababababababababababababababababababababababababababab"
  }
}
END_FILE
mkdir -p bin
cat > bin/render <<'END_FILE'
#!/usr/bin/python3
import json
print(json.dumps(["docker","run","desk.example.test/status:latest"]))
END_FILE
chmod 755 bin/render
chown -hR omarchy:omarchy /home/omarchy/casework
SETUP
WORKDIR /home/omarchy
