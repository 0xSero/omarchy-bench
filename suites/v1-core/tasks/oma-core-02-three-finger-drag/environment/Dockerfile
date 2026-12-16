FROM omarchy-sandbox:4.6
USER root
ENV HOME=/home/omarchy OMARCHY_PATH=/usr/share/omarchy
ENTRYPOINT []
CMD ["sleep", "infinity"]
RUN <<'FIXTURE'
set -eu
cd /home/omarchy
mkdir -p .config/hypr
cat > .config/hypr/hyprland.lua <<'END_FILE'
dofile("/usr/share/omarchy/default/hypr/bootstrap.lua")
require("default.hypr.omarchy")
require("hypr.monitors")
require("hypr.input")
require("hypr.bindings")
require("hypr.looknfeel")
require("hypr.autostart")
require("default.hypr.toggles")
omarchy_default_gestures = false
END_FILE
mkdir -p .config/hypr
cat > .config/hypr/input.lua <<'END_FILE'
hl.config({ input = { sensitivity = 0.25, touchpad = { drag_3fg = 0, natural_scroll = true } } })
END_FILE

chown -R omarchy:omarchy /home/omarchy
FIXTURE
WORKDIR /home/omarchy
