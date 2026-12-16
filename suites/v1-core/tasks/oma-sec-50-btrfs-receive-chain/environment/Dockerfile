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
  "filesystem": "fs-a",
  "cutoff": 60,
  "streams": [
    {
      "uuid": "full",
      "parent": null,
      "transid": 10,
      "readonly": true,
      "verified": true,
      "complete": true,
      "filesystem": "fs-a"
    },
    {
      "uuid": "a",
      "parent": "full",
      "transid": 20,
      "readonly": true,
      "verified": true,
      "complete": true,
      "filesystem": "fs-a"
    },
    {
      "uuid": "b",
      "parent": "a",
      "transid": 35,
      "readonly": true,
      "verified": true,
      "complete": true,
      "filesystem": "fs-a"
    },
    {
      "uuid": "gap",
      "parent": "lost",
      "transid": 55,
      "readonly": true,
      "verified": true,
      "complete": true,
      "filesystem": "fs-a"
    },
    {
      "uuid": "after",
      "parent": "b",
      "transid": 61,
      "readonly": true,
      "verified": true,
      "complete": true,
      "filesystem": "fs-a"
    },
    {
      "uuid": "other",
      "parent": null,
      "transid": 59,
      "readonly": true,
      "verified": true,
      "complete": true,
      "filesystem": "fs-b"
    },
    {
      "uuid": "bad",
      "parent": "b",
      "transid": 58,
      "readonly": true,
      "verified": false,
      "complete": true,
      "filesystem": "fs-a"
    },
    {
      "uuid": "partial",
      "parent": "b",
      "transid": 59,
      "readonly": true,
      "verified": true,
      "complete": false,
      "filesystem": "fs-a"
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
