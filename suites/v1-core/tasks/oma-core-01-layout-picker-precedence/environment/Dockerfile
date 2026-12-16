FROM omarchy-sandbox:4.6
USER root
ENV HOME=/home/omarchy OMARCHY_PATH=/usr/share/omarchy
ENTRYPOINT []
CMD ["sleep", "infinity"]
RUN <<'FIXTURE'
set -eu
cd /home/omarchy
mkdir -p .config/omarchy
cat > .config/omarchy/keyboard-layouts <<'END_FILE'
XKBLAYOUT=us,de
XKBVARIANT=intl,
END_FILE
mkdir -p .config/hypr
cat > .config/hypr/input.lua <<'END_FILE'
hl.config({ input = { kb_layout = "us", kb_variant = "intl", repeat_rate = 35, repeat_delay = 220 } })
END_FILE

chown -R omarchy:omarchy /home/omarchy
FIXTURE
WORKDIR /home/omarchy
