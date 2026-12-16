FROM omarchy-sandbox:4.6
USER root
ENTRYPOINT []
SHELL ["/bin/bash", "-o", "pipefail", "-c"]
RUN mkdir -p /opt/fixture-integrity && LC_ALL=C tar --sort=name --numeric-owner -cf - -C /usr/share omarchy | sha256sum > /opt/fixture-integrity/vendor.sha256
RUN <<'SETUP'
set -eu
mkdir -p /home/omarchy/casework
cd /home/omarchy/casework
mkdir -p libexec
cat > libexec/desktop-bus <<'END_FILE'
#!/usr/bin/python3
import json
import os
import sys

message = json.dumps(sys.argv[1:], ensure_ascii=False)
if "DESKTOP_TRACE" in os.environ:
    with open(os.environ["DESKTOP_TRACE"], "a", encoding="utf-8") as trace:
        print(message, file=trace)
print(message)
END_FILE
chmod 755 libexec/desktop-bus
mkdir -p bin
cat > bin/toast <<'END_FILE'
#!/usr/bin/env bash
set -euo pipefail
"$(dirname "$0")/../libexec/desktop-bus" notify -- "<b>$1</b>
$2"
END_FILE
chmod 755 bin/toast
chown -hR omarchy:omarchy /home/omarchy/casework
SETUP
WORKDIR /home/omarchy
