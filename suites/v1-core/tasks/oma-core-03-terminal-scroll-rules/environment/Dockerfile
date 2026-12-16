FROM omarchy-sandbox:4.6
USER root
ENV HOME=/home/omarchy OMARCHY_PATH=/usr/share/omarchy
ENTRYPOINT []
CMD ["sleep", "infinity"]
RUN <<'FIXTURE'
set -eu
cd /home/omarchy
mkdir -p .config/hypr
cat > .config/hypr/input.lua <<'END_FILE'
hl.config({ input = { sensitivity = 0.15 } })
o.window(".*", { scroll_touchpad = 0.2 })
END_FILE

chown -R omarchy:omarchy /home/omarchy
FIXTURE
WORKDIR /home/omarchy
