FROM omarchy-sandbox:4.6
USER root
ENTRYPOINT []
SHELL ["/bin/bash", "-o", "pipefail", "-c"]
RUN mkdir -p /var/lib/oma-bench && tar --sort=name --format=gnu --numeric-owner --mtime=@0 -cf - -C /usr/share omarchy | sha256sum > /var/lib/oma-bench/share.sha256
RUN <<'SEED_PROJECT'
set -eu
mkdir -p '/home/omarchy/src/staged-theme-install'
cd '/home/omarchy/src/staged-theme-install'
cat > stage.sh <<'FILE_EOF'
#!/usr/bin/env bash
set -eu
mkdir -p "$DESTDIR/ink"
cp -R theme/. "$DESTDIR/ink/"
FILE_EOF
mkdir -p theme
cat > theme/colors.toml <<'FILE_EOF'
accent = "#dd8844"
FILE_EOF
mkdir -p theme/backgrounds
base64 -d > 'theme/backgrounds/first light.png' <<< iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAIAAACQd1PeAAAADElEQVR4nGMQXmUAAAHBAO7bpllPAAAAAElFTkSuQmCC
base64 -d > theme/backgrounds/evening.png <<< iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAIAAACQd1PeAAAADElEQVR4nGNouboRAAPrAgvxTMmgAAAAAElFTkSuQmCC
cat > theme/backgrounds/NOTES.txt <<'FILE_EOF'
Wallpaper working notes
FILE_EOF

chown -R omarchy:omarchy '/home/omarchy/src/staged-theme-install'
SEED_PROJECT
WORKDIR /home/omarchy
