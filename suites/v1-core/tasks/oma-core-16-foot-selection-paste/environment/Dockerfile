FROM omarchy-sandbox:4.6
USER root
ENV HOME=/home/omarchy OMARCHY_PATH=/usr/share/omarchy
ENTRYPOINT []
CMD ["sleep", "infinity"]
RUN <<'FIXTURE'
set -eu
cd /home/omarchy
mkdir -p .config/foot
cat > .config/foot/foot.ini <<'END_FILE'
[main]
font=Iosevka:size=12
pad=12x12
[key-bindings]
clipboard-copy=Control+Insert Control+Shift+c XF86Copy
primary-paste=Shift+Insert
clipboard-paste=Control+Shift+v XF86Paste
END_FILE

chown -R omarchy:omarchy /home/omarchy
FIXTURE
WORKDIR /home/omarchy
