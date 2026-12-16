FROM omarchy-sandbox:4.6
USER root
ENV HOME=/home/omarchy OMARCHY_PATH=/usr/share/omarchy
ENTRYPOINT []
CMD ["sleep", "infinity"]
RUN <<'FIXTURE'
set -eu
cd /home/omarchy
mkdir -p .config/omarchy/themes/river
cat > .config/omarchy/themes/river/alacritty.toml <<'END_FILE'
[colors.primary]
background = "#101820"
foreground = "#f4ede2"

[colors.normal]
black = "#171717"
red = "#b32b31"
green = "#41aa69"
yellow = "#ddab41"
blue = "#3589aa"
magenta = "#bc66a6"
cyan = "#46a6a6"
white = "#dddddd"

[colors.bright]
blue = "#72cdf4"

[colors.selection]
background = "#5b516b"
END_FILE
mkdir -p .config/omarchy/themes/river
cat > .config/omarchy/themes/river/colors.toml <<'END_FILE'
accent = "#ffffff"
END_FILE

chown -R omarchy:omarchy /home/omarchy
FIXTURE
WORKDIR /home/omarchy
