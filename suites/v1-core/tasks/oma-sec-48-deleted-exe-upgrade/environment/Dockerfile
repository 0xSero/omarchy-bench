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
  "processes": [
    {
      "pid": 82,
      "exe": "/usr/bin/desk (deleted)",
      "start": 100
    },
    {
      "pid": 10,
      "exe": "/opt/local (deleted)",
      "start": 101
    },
    {
      "pid": 11,
      "exe": "/usr/bin/desk",
      "start": 120
    },
    {
      "pid": 12,
      "exe": "/usr/bin/desk (deleted)",
      "start": 119
    }
  ],
  "owners": {
    "/usr/bin/desk": "desk-shell"
  },
  "upgrades": [
    {
      "package": "desk-shell",
      "time": 119
    },
    {
      "package": "other",
      "time": 132
    }
  ]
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
