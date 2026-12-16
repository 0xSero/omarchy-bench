FROM omarchy-sandbox:4.6
USER root
ENV HOME=/home/omarchy OMARCHY_PATH=/usr/share/omarchy
ENTRYPOINT []
CMD ["sleep", "infinity"]
RUN <<'FIXTURE'
set -eu
cd /home/omarchy
mkdir -p .config/hypr
cat > .config/hypr/hyprsunset.conf <<'END_FILE'
profile {
 time = 06:30
 temperature = 3800
}
profile {
 time = 06:30
 identity = true
}
END_FILE
mkdir -p .config/hypr
cat > .config/hypr/autostart.lua <<'END_FILE'
o.launch_on_start("clipboard-sync")
o.launch_on_start("hyprsunset")
o.launch_on_start("hyprsunset")
END_FILE

chown -R omarchy:omarchy /home/omarchy
FIXTURE
WORKDIR /home/omarchy
