FROM omarchy-sandbox:4.6
USER root
ENV HOME=/home/omarchy OMARCHY_PATH=/usr/share/omarchy
ENTRYPOINT []
CMD ["sleep", "infinity"]
RUN <<'FIXTURE'
set -eu
cd /home/omarchy
mkdir -p .config/systemd/user
cat > .config/systemd/user/evening-palette.service <<'END_FILE'
[Unit]
Description=Apply the evening palette

[Service]
Type=oneshot
Environment=OMARCHY_THEME_WAIT=0
ExecStart=/usr/bin/omarchy-theme-set tokyo-night
END_FILE
mkdir -p .config/systemd/user
cat > .config/systemd/user/evening-palette.timer <<'END_FILE'
[Unit]
Description=Schedule evening palette

[Timer]
OnCalendar=*-*-* 07:45:00
Persistent=false
Unit=evening-palette.service

[Install]
WantedBy=timers.target
END_FILE

chown -R omarchy:omarchy /home/omarchy
FIXTURE
WORKDIR /home/omarchy
