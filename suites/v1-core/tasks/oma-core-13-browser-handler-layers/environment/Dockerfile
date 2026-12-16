FROM omarchy-sandbox:4.6
USER root
ENV HOME=/home/omarchy OMARCHY_PATH=/usr/share/omarchy
ENTRYPOINT []
CMD ["sleep", "infinity"]
RUN <<'FIXTURE'
set -eu
cd /home/omarchy
mkdir -p .config
cat > .config/mimeapps.list <<'END_FILE'
[Default Applications]
x-scheme-handler/http=omarchy-browser.desktop
x-scheme-handler/https=omarchy-browser.desktop
text/html=omarchy-browser.desktop
application/pdf=org.pwmt.zathura.desktop
END_FILE
mkdir -p .config
cat > .config/hyprland-mimeapps.list <<'END_FILE'
[Default Applications]
x-scheme-handler/http=firefox.desktop
x-scheme-handler/https=firefox.desktop
image/png=omaview.desktop
END_FILE

chown -R omarchy:omarchy /home/omarchy
FIXTURE
WORKDIR /home/omarchy
