FROM omarchy-sandbox:4.6
USER root
ENTRYPOINT []
SHELL ["/bin/bash", "-o", "pipefail", "-c"]
RUN mkdir -p /opt/fixture-integrity && LC_ALL=C tar --sort=name --numeric-owner -cf - -C /usr/share omarchy | sha256sum > /opt/fixture-integrity/vendor.sha256
RUN <<'SETUP'
set -eu
mkdir -p /home/omarchy/casework
cd /home/omarchy/casework
mkdir -p usr/share/libalpm/hooks
cat > usr/share/libalpm/hooks/80-desk-cache.hook <<'END_FILE'
[Trigger]
Operation = Upgrade
Type = Package
Target = omarchy

[Action]
Description = Refresh desktop cache
When = PostTransaction
Exec = /usr/bin/true
END_FILE
mkdir -p etc/pacman.d/hooks
cat > etc/pacman.d/hooks/80-desk-cache.hook <<'END_FILE'
[Trigger]
Operation = Upgrade
Type = Package
Target = omarchy

[Action]
Description = Unreviewed local override
When = PostTransaction
Exec = /usr/bin/true
END_FILE
mkdir -p etc/pacman.d/hooks
cat > etc/pacman.d/hooks/95-kernel.hook <<'END_FILE'
[Trigger]
Operation = Upgrade
Type = Package
Target = linux

[Action]
Description = Record kernel transaction
When = PostTransaction
Exec = /usr/bin/true
END_FILE
chown -hR omarchy:omarchy /home/omarchy/casework
SETUP
WORKDIR /home/omarchy
