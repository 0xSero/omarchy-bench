FROM omarchy-sandbox:4.6
USER root
ENTRYPOINT []
SHELL ["/bin/bash", "-o", "pipefail", "-c"]
RUN mkdir -p /opt/fixture-integrity && LC_ALL=C tar --sort=name --numeric-owner -cf - -C /usr/share omarchy | sha256sum > /opt/fixture-integrity/vendor.sha256
RUN <<'SETUP'
set -eu
mkdir -p /home/omarchy/casework
cd /home/omarchy/casework
cat > evidence.json <<'END_FILE'
{
  "mtree": [
    {
      "path": "etc/desk.conf",
      "sha256": "1111111111111111111111111111111111111111111111111111111111111111",
      "backup": true
    },
    {
      "path": "usr/bin/desk",
      "sha256": "1111111111111111111111111111111111111111111111111111111111111111",
      "backup": false
    },
    {
      "path": "usr/share/manual",
      "sha256": "1111111111111111111111111111111111111111111111111111111111111111",
      "backup": false
    },
    {
      "path": "etc/absent.conf",
      "sha256": "2222222222222222222222222222222222222222222222222222222222222222",
      "backup": true
    }
  ],
  "observed": {
    "etc/desk.conf": "2222222222222222222222222222222222222222222222222222222222222222",
    "usr/bin/desk": "2222222222222222222222222222222222222222222222222222222222222222",
    "usr/share/manual": "1111111111111111111111111111111111111111111111111111111111111111",
    "var/cache/local": "1111111111111111111111111111111111111111111111111111111111111111"
  }
}
END_FILE
mkdir -p bin
cat > bin/audit <<'END_FILE'
#!/usr/bin/python3
print("null")
END_FILE
chmod 755 bin/audit
chown -hR omarchy:omarchy /home/omarchy/casework
SETUP
WORKDIR /home/omarchy
