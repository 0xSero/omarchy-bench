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
  "packages": [
    {
      "name": "desk",
      "reason": "explicit",
      "depends": [
        "ui"
      ]
    },
    {
      "name": "ui",
      "reason": "dependency",
      "depends": [
        "common"
      ]
    },
    {
      "name": "common",
      "reason": "dependency",
      "depends": []
    },
    {
      "name": "legacy-font",
      "reason": "dependency",
      "depends": []
    },
    {
      "name": "cycle-a",
      "reason": "dependency",
      "depends": [
        "cycle-b"
      ]
    },
    {
      "name": "cycle-b",
      "reason": "dependency",
      "depends": [
        "cycle-a"
      ]
    },
    {
      "name": "operator-tool",
      "reason": "dependency",
      "depends": [
        "codec"
      ]
    },
    {
      "name": "codec",
      "reason": "dependency",
      "depends": []
    }
  ],
  "keep": [
    "operator-tool"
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
