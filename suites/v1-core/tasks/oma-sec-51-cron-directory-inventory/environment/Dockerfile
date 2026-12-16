FROM omarchy-sandbox:4.6
USER root
ENTRYPOINT []
SHELL ["/bin/bash", "-o", "pipefail", "-c"]
RUN mkdir -p /opt/fixture-integrity && LC_ALL=C tar --sort=name --numeric-owner -cf - -C /usr/share omarchy | sha256sum > /opt/fixture-integrity/vendor.sha256
RUN <<'SETUP'
set -eu
mkdir -p /home/omarchy/casework
cd /home/omarchy/casework
mkdir -p daily
cat > daily/desk-index <<'END_FILE'
#!/bin/sh
# approved inventory refresh
exit 0
END_FILE
chmod 755 daily/desk-index
mkdir -p daily
cat > daily/desk-metrics <<'END_FILE'
#!/bin/sh
# unreviewed local revision
exit 0
END_FILE
chmod 755 daily/desk-metrics
mkdir -p daily
cat > daily/old.bak <<'END_FILE'
# archived
END_FILE
chmod 755 daily/old.bak
mkdir -p daily
cat > daily/local-job <<'END_FILE'
# no operation
END_FILE
chmod 700 daily/local-job
cat > approved.json <<'END_FILE'
{
  "desk-index": "e81a104a0f0361263eb748fa7533069aabb1aae104eca3ea36e1e475672edb11",
  "desk-metrics": "e81a104a0f0361263eb748fa7533069aabb1aae104eca3ea36e1e475672edb11",
  "desk-scrub": "e81a104a0f0361263eb748fa7533069aabb1aae104eca3ea36e1e475672edb11"
}
END_FILE
mkdir -p bin
cat > bin/audit <<'END_FILE'
#!/usr/bin/python3
print("{}")
END_FILE
chmod 755 bin/audit
chown -hR omarchy:omarchy /home/omarchy/casework
SETUP
WORKDIR /home/omarchy
