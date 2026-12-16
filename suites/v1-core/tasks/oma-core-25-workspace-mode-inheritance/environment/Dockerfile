FROM omarchy-sandbox:4.6
USER root
ENV HOME=/home/omarchy OMARCHY_PATH=/usr/share/omarchy
ENTRYPOINT []
CMD ["sleep", "infinity"]
RUN <<'FIXTURE'
set -eu
cd /home/omarchy
mkdir -p .local/state/omarchy/workspace-layouts
cat > .local/state/omarchy/workspace-layouts/2.lua <<'END_FILE'
o.workspace_mode({ workspace = "2", mode = "dwindle" })
END_FILE
mkdir -p .local/state/omarchy/workspace-layouts
cat > .local/state/omarchy/workspace-layouts/4.lua <<'END_FILE'
o.workspace_mode({ workspace = "2", mode = "scrolling" })
END_FILE
mkdir -p .local/state/omarchy/workspace-layouts
cat > .local/state/omarchy/workspace-layouts/7.lua <<'END_FILE'
o.workspace_mode({ workspace = "7", mode = "scrolling" })
END_FILE
mkdir -p .local/state/omarchy/workspace-layouts
cat > .local/state/omarchy/workspace-layouts/9.lua <<'END_FILE'
-- Leave the tablet canvas floating.
o.workspace_mode({ workspace = "9", mode = "floating" })
END_FILE

chown -R omarchy:omarchy /home/omarchy
FIXTURE
WORKDIR /home/omarchy
