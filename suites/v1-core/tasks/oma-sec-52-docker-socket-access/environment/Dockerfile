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
  "socket": {
    "gid": 975,
    "mode": "0660"
  },
  "users": [
    {
      "name": "omarchy",
      "primary_gid": 1000,
      "supplementary": [
        975
      ]
    },
    {
      "name": "ci",
      "primary_gid": 975,
      "supplementary": []
    },
    {
      "name": "guest",
      "primary_gid": 1002,
      "supplementary": []
    },
    {
      "name": "root",
      "primary_gid": 0,
      "supplementary": [
        975
      ]
    },
    {
      "name": "deskbot",
      "primary_gid": 999,
      "supplementary": []
    }
  ],
  "acl": {
    "mask": "rw-",
    "users": {
      "deskbot": "rw-",
      "ci": "r--"
    }
  },
  "root_user": "root"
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
