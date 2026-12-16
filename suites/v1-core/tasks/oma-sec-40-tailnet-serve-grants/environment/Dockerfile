FROM omarchy-sandbox:4.6
USER root
ENTRYPOINT []
SHELL ["/bin/bash", "-o", "pipefail", "-c"]
RUN mkdir -p /opt/fixture-integrity && LC_ALL=C tar --sort=name --numeric-owner -cf - -C /usr/share omarchy | sha256sum > /opt/fixture-integrity/vendor.sha256
RUN <<'SETUP'
set -eu
mkdir -p /home/omarchy/casework
cd /home/omarchy/casework
mkdir -p net
cat > net/serve.json <<'END_FILE'
{
  "TCP": {
    "443": {
      "HTTPS": true
    }
  },
  "Web": {
    "desk.fixture.ts.net:443": {
      "Handlers": {
        "/": {
          "Proxy": "http://127.0.0.1:7010"
        }
      }
    }
  },
  "AllowFunnel": {
    "desk.fixture.ts.net:443": true
  }
}
END_FILE
mkdir -p net
cat > net/policy.json <<'END_FILE'
{
  "groups": {
    "group:desk": [
      "operator@example.test"
    ]
  },
  "tagOwners": {
    "tag:desk": [
      "autogroup:admin"
    ],
    "tag:metrics": [
      "autogroup:admin"
    ]
  },
  "grants": [
    {
      "src": [
        "*"
      ],
      "dst": [
        "tag:desk"
      ],
      "ip": [
        "*"
      ]
    },
    {
      "src": [
        "tag:desk"
      ],
      "dst": [
        "tag:metrics"
      ],
      "ip": [
        "tcp:9100"
      ]
    }
  ]
}
END_FILE
chown -hR omarchy:omarchy /home/omarchy/casework
SETUP
WORKDIR /home/omarchy
