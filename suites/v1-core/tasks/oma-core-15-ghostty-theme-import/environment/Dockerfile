FROM omarchy-sandbox:4.6
USER root
ENV HOME=/home/omarchy OMARCHY_PATH=/usr/share/omarchy
ENTRYPOINT []
CMD ["sleep", "infinity"]
RUN <<'FIXTURE'
set -eu
cd /home/omarchy
mkdir -p .config/ghostty
cat > .config/ghostty/config <<'END_FILE'
config-file = ?"~/.config/omarchy/current/theme/ghostty.conf"
font-family = "Iosevka"
font-size = 13
shell-integration-features = ssh-env
shell-integration-features = no-cursor
keybind = ctrl+insert=copy_to_clipboard
END_FILE

chown -R omarchy:omarchy /home/omarchy
FIXTURE
WORKDIR /home/omarchy
