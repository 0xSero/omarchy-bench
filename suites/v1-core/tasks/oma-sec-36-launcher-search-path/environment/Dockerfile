FROM omarchy-sandbox:4.6
USER root
ENTRYPOINT []
SHELL ["/bin/bash", "-o", "pipefail", "-c"]
RUN mkdir -p /opt/fixture-integrity && LC_ALL=C tar --sort=name --numeric-owner -cf - -C /usr/share omarchy | sha256sum > /opt/fixture-integrity/vendor.sha256
RUN <<'SETUP'
set -eu
mkdir -p /home/omarchy/casework
cd /home/omarchy/casework
mkdir -p bin
cat > bin/launch-env <<'END_FILE'
#!/usr/bin/python3
import json, os
print(json.dumps(dict(PATH=os.getenv("PATH",""),DISPLAY=os.getenv("DISPLAY",""))))
END_FILE
chmod 755 bin/launch-env
chown -hR omarchy:omarchy /home/omarchy/casework
SETUP
WORKDIR /home/omarchy
