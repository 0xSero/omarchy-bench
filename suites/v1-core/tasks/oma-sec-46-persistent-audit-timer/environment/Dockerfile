FROM omarchy-sandbox:4.6
USER root
ENTRYPOINT []
SHELL ["/bin/bash", "-o", "pipefail", "-c"]
RUN mkdir -p /opt/fixture-integrity && LC_ALL=C tar --sort=name --numeric-owner -cf - -C /usr/share omarchy | sha256sum > /opt/fixture-integrity/vendor.sha256
RUN <<'SETUP'
set -eu
mkdir -p /home/omarchy/casework
cd /home/omarchy/casework
mkdir -p user
cat > user/desk-audit.timer <<'END_FILE'
[Unit]
Description=Wake the deferred state audit

[Timer]
OnBootSec=15min
Persistent=false
RandomizedDelaySec=300
Unit=desk-audit.service

[Install]
WantedBy=timers.target
END_FILE
mkdir -p user
cat > user/desk-audit.service <<'END_FILE'
[Unit]
Description=Deferred state audit

[Service]
Type=oneshot
ExecStart=/usr/bin/true
END_FILE
mkdir -p user
cat > user/sync.timer <<'END_FILE'
[Timer]
OnBootSec=1h
END_FILE
mkdir -p user/timers.target.wants
ln -s ../sync.timer user/timers.target.wants/sync.timer
ln -s ../desk-audit.service user/timers.target.wants/desk-audit.service
chown -hR omarchy:omarchy /home/omarchy/casework
SETUP
WORKDIR /home/omarchy
