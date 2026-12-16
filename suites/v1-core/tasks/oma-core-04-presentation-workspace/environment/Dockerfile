FROM omarchy-sandbox:4.6
USER root
ENV HOME=/home/omarchy OMARCHY_PATH=/usr/share/omarchy
ENTRYPOINT []
CMD ["sleep", "infinity"]
RUN <<'FIXTURE'
set -eu
cd /home/omarchy
mkdir -p .config/hypr
cat > .config/hypr/looknfeel.lua <<'END_FILE'
hl.config({ general = { gaps_in = 0, layout = "scrolling", border_size = 1 }, decoration = { rounding = 6 } })
hl.config({ animations = { enabled = true }, general = { gaps_in = 4, gaps_out = 8 } })
END_FILE

chown -R omarchy:omarchy /home/omarchy
FIXTURE
WORKDIR /home/omarchy
