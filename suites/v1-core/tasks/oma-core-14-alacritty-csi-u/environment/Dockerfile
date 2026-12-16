FROM omarchy-sandbox:4.6
USER root
ENV HOME=/home/omarchy OMARCHY_PATH=/usr/share/omarchy
ENTRYPOINT []
CMD ["sleep", "infinity"]
RUN <<'FIXTURE'
set -eu
cd /home/omarchy
mkdir -p .config/alacritty
cat > .config/alacritty/alacritty.toml <<'END_FILE'
[font]
size = 13
[keyboard]
bindings = [
  { key = "Insert", mods = "Shift", action = "Paste" },
  { key = "Return", mods = "Shift", chars = "\\e[13;2u" },
  { key = "Return", mods = "Alt|Shift", chars = "\u001b[13;2u" },
]
END_FILE

chown -R omarchy:omarchy /home/omarchy
FIXTURE
WORKDIR /home/omarchy
