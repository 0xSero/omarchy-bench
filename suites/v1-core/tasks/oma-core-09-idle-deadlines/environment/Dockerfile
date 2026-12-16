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
    "screensaver": 3,
    "lock": 2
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
  "plugins": []
}
END_FILE
mkdir -p Recovery
cat > Recovery/hypridle.conf <<'END_FILE'
listener {
    timeout = 180
    on-timeout = omarchy-launch-screensaver
}
END_FILE

chown -R omarchy:omarchy /home/omarchy
FIXTURE
WORKDIR /home/omarchy
