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
  "unit": "desk-shell.service",
  "cores": [
    {
      "_BOOT_ID": "ac",
      "COREDUMP_PID": "42",
      "COREDUMP_USER_UNIT": "desk-shell.service",
      "COREDUMP_EXE": "/usr/bin/desk",
      "COREDUMP_SIGNAL_NAME": "SIGABRT"
    },
    {
      "_BOOT_ID": "ab",
      "COREDUMP_PID": "42",
      "COREDUMP_USER_UNIT": "desk-shell.service",
      "COREDUMP_EXE": "/usr/bin/desk",
      "COREDUMP_SIGNAL_NAME": "SIGSEGV"
    },
    {
      "_BOOT_ID": "ac",
      "COREDUMP_PID": "72",
      "COREDUMP_USER_UNIT": "other.service",
      "COREDUMP_EXE": "/usr/bin/other",
      "COREDUMP_SIGNAL_NAME": "SIGABRT"
    }
  ],
  "journal": [
    {
      "_BOOT_ID": "ab",
      "_PID": "42",
      "__REALTIME_TIMESTAMP": "9",
      "MESSAGE": "layout lost"
    },
    {
      "_BOOT_ID": "ac",
      "_PID": "11",
      "__REALTIME_TIMESTAMP": "99",
      "MESSAGE": "unrelated"
    },
    {
      "_BOOT_ID": "ab",
      "_PID": "42",
      "__REALTIME_TIMESTAMP": "19",
      "MESSAGE": "renderer quit"
    },
    {
      "_BOOT_ID": "ac",
      "_PID": "42",
      "__REALTIME_TIMESTAMP": "20",
      "MESSAGE": "profile mismatch"
    },
    {
      "_BOOT_ID": "ad",
      "_PID": "42",
      "__REALTIME_TIMESTAMP": "66",
      "MESSAGE": "old boot"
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
