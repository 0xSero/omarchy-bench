FROM omarchy-sandbox:4.6
USER root
ENV HOME=/home/omarchy OMARCHY_PATH=/usr/share/omarchy
ENTRYPOINT []
CMD ["sleep", "infinity"]
RUN <<'FIXTURE'
set -eu
cd /home/omarchy
mkdir -p .config/omarchy
cat > .config/omarchy/shell.json <<'END_FILE'
{
  "version": 1,
  "idle": {
    "screensaver": 150,
    "lock": 300
  },
  "bar": {
    "position": "left",
    "background": "none",
    "layout": {
      "left": [
        {
          "id": "omarchy.menu"
        }
      ],
      "center": [
        {
          "id": "omarchy.clock",
          "format": "HH:mm"
        }
      ],
      "right": [
        {
          "id": "omarchy.tray"
        },
        {
          "id": "omarchy.power"
        }
      ]
    }
  },
  "plugins": [],
  "dock": {
    "position": "bottom",
    "background": "auto",
    "pinned": [
      "folio.desktop",
      "obsolete-app",
      "folio",
      "Ops Room.desktop",
      "omarchy-terminal",
      "Ops Room"
    ]
  }
}
END_FILE
mkdir -p .local/share/applications
cat > '.local/share/applications/Ops Room.desktop' <<'END_FILE'
[Desktop Entry]
Type=Application
Name=Ops Room
Exec=omarchy-launch-webapp https://ops.example.test/
Terminal=false
END_FILE

chown -R omarchy:omarchy /home/omarchy
FIXTURE
WORKDIR /home/omarchy
