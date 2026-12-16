FROM omarchy-sandbox:4.6
USER root
ENV HOME=/home/omarchy OMARCHY_PATH=/usr/share/omarchy
ENTRYPOINT []
CMD ["sleep", "infinity"]
RUN <<'FIXTURE'
set -eu
cd /home/omarchy
mkdir -p .config/omarchy/extensions
cat > .config/omarchy/extensions/omarchy-menu.jsonc <<'END_FILE'
{
  "personal": {
    "label": "Personal"
  },
  "workfiles": {
    "label": "Work files",
    "action": "folio /tmp"
  },
  "personal.calc": {
    "label": "Calculator",
    "action": "omacalc"
  }
}
END_FILE

chown -R omarchy:omarchy /home/omarchy
FIXTURE
WORKDIR /home/omarchy
