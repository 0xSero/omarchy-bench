FROM omarchy-sandbox:4.6
USER root
ENV HOME=/home/omarchy OMARCHY_PATH=/usr/share/omarchy
ENTRYPOINT []
CMD ["sleep", "infinity"]
RUN <<'FIXTURE'
set -eu
cd /home/omarchy
mkdir -p .local/state/omarchy/current
cat > .local/state/omarchy/current/theme.name <<'END_FILE'
river
END_FILE
mkdir -p .local/state/omarchy/theme-backgrounds
cat > .local/state/omarchy/theme-backgrounds/river <<'END_FILE'
/home/omarchy/.local/state/omarchy/current/next-theme/backgrounds/02-blue-hour.png
END_FILE
mkdir -p .local/state/omarchy/theme-backgrounds
cat > .local/state/omarchy/theme-backgrounds/sand <<'END_FILE'
/home/omarchy/.config/omarchy/backgrounds/sand/01-dune.png
END_FILE
mkdir -p .config/omarchy/backgrounds/river
printf %s iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAIAAACQd1PeAAAADElEQVR4nGPQtMkCAAFhANCkqzt0AAAAAElFTkSuQmCC | base64 -d > .config/omarchy/backgrounds/river/02-blue-hour.png
mkdir -p .config/omarchy/backgrounds/sand
printf %s iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAIAAACQd1PeAAAADElEQVR4nGM40m8EAAOgAYZglEWOAAAAAElFTkSuQmCC | base64 -d > .config/omarchy/backgrounds/sand/01-dune.png
ln -sfn next-theme/backgrounds/02-blue-hour.png .local/state/omarchy/current/background
chown -R omarchy:omarchy /home/omarchy
FIXTURE
WORKDIR /home/omarchy
