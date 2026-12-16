FROM omarchy-sandbox:4.6
USER root
ENTRYPOINT []
SHELL ["/bin/bash", "-o", "pipefail", "-c"]
RUN mkdir -p /opt/fixture-integrity && LC_ALL=C tar --sort=name --numeric-owner -cf - -C /usr/share omarchy | sha256sum > /opt/fixture-integrity/vendor.sha256
RUN <<'SETUP'
set -eu
mkdir -p /home/omarchy/casework
cd /home/omarchy/casework
mkdir -p vendor
cat > vendor/desk-index.service <<'END_FILE'
[Unit]
Description=Workstation index refresh

[Service]
Type=oneshot
ExecStart=/usr/bin/true
END_FILE
mkdir -p user/desk-index.service.d
cat > user/desk-index.service.d/50-sandbox.conf <<'END_FILE'
[Service]
UMask=0022
END_FILE
chown -hR omarchy:omarchy /home/omarchy/casework
SETUP
WORKDIR /home/omarchy
