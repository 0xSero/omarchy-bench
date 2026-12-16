FROM omarchy-sandbox:4.6
USER root
ENV HOME=/home/omarchy OMARCHY_PATH=/usr/share/omarchy
ENTRYPOINT []
CMD ["sleep", "infinity"]
RUN <<'FIXTURE'
set -eu
cd /home/omarchy
mkdir -p .local/share/applications
cat > '.local/share/applications/Field Map.desktop' <<'END_FILE'
[Desktop Entry]
Type=Application
Name=Field Map
Exec=omarchy-launch-webapp https://old.example.test
Terminal=false
Icon=field-map
StartupWMClass=chromium
END_FILE

chown -R omarchy:omarchy /home/omarchy
FIXTURE
WORKDIR /home/omarchy
