FROM omarchy-sandbox:4.6
USER root
ENV HOME=/home/omarchy OMARCHY_PATH=/usr/share/omarchy
ENTRYPOINT []
CMD ["sleep", "infinity"]
RUN <<'FIXTURE'
set -eu
cd /home/omarchy
mkdir -p .config/omarchy/themed
cat > .config/omarchy/themed/desk-notes.toml.tpl <<'END_FILE'
[editor]
line_numbers = true
[colors]
paper = "#101010"
ink = "#aaaaaa"
caret = "#12aa77"
END_FILE

chown -R omarchy:omarchy /home/omarchy
FIXTURE
WORKDIR /home/omarchy
