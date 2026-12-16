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
      ],
      "centerBegin": [
        {
          "id": "omacom.elsewhen",
          "zones": "Asia/Tokyo,Europe/Paris"
        },
        {
          "id": "omarchy.weather"
        }
      ]
    }
  },
  "plugins": [
    "personal.clock-face",
    "omacom.elsewhen"
  ]
}
END_FILE

chown -R omarchy:omarchy /home/omarchy
FIXTURE
WORKDIR /home/omarchy
