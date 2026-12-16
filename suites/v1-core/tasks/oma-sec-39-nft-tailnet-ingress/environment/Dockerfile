FROM omarchy-sandbox:4.6
USER root
ENTRYPOINT []
SHELL ["/bin/bash", "-o", "pipefail", "-c"]
RUN mkdir -p /opt/fixture-integrity && LC_ALL=C tar --sort=name --numeric-owner -cf - -C /usr/share omarchy | sha256sum > /opt/fixture-integrity/vendor.sha256
RUN <<'SETUP'
set -eu
mkdir -p /home/omarchy/casework
cd /home/omarchy/casework
mkdir -p rules
cat > rules/desk.nft <<'END_FILE'
table inet desk {
    chain input {
        type filter hook input priority 0; policy accept;
        iifname "lo" accept
        ct state established,related accept
        tcp dport 22 accept
    }
}
END_FILE
chown -hR omarchy:omarchy /home/omarchy/casework
SETUP
WORKDIR /home/omarchy
