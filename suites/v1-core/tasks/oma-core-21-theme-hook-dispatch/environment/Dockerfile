FROM omarchy-sandbox:4.6
USER root
ENV HOME=/home/omarchy OMARCHY_PATH=/usr/share/omarchy
ENTRYPOINT []
CMD ["sleep", "infinity"]
RUN <<'FIXTURE'
set -eu
cd /home/omarchy
mkdir -p .config/omarchy/hooks/theme-set.d
cat > .config/omarchy/hooks/theme-set.d/50-notebook.sample <<'END_FILE'
#!/usr/bin/env bash
set -eu
mkdir -p "$HOME/.local/state/notebook"
printf '%s\n' "$*" >> "$HOME/.local/state/notebook/theme"
END_FILE
mkdir -p .config/omarchy/hooks/theme-set.d
cat > .config/omarchy/hooks/theme-set.d/90-audit <<'END_FILE'
#!/usr/bin/env bash
mkdir -p "$HOME/.local/state/notebook"
printf '%s\n' "$1" >> "$HOME/.local/state/notebook/audit"
END_FILE

chown -R omarchy:omarchy /home/omarchy
FIXTURE
WORKDIR /home/omarchy
