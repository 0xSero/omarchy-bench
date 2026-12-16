FROM omarchy-sandbox:4.6
USER root
ENTRYPOINT []
SHELL ["/bin/bash", "-o", "pipefail", "-c"]
RUN mkdir -p /opt/fixture-integrity && LC_ALL=C tar --sort=name --numeric-owner -cf - -C /usr/share omarchy | sha256sum > /opt/fixture-integrity/vendor.sha256
RUN <<'SETUP'
set -eu
mkdir -p /home/omarchy/casework
cd /home/omarchy/casework
mkdir -p image/usr/lib/sysctl.d
cat > image/usr/lib/sysctl.d/40-net.conf <<'END_FILE'
net.ipv4.ip_forward = 1
END_FILE
mkdir -p image/etc/sysctl.d
cat > image/etc/sysctl.d/70-local.conf <<'END_FILE'
net.ipv4.ip_forward = 0
END_FILE
mkdir -p bin
cat > bin/trace <<'END_FILE'
#!/usr/bin/python3
print("null")
END_FILE
chmod 755 bin/trace
chown -hR omarchy:omarchy /home/omarchy/casework
SETUP
WORKDIR /home/omarchy
