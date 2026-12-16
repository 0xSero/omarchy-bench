FROM omarchy-sandbox:4.6
USER root
ENTRYPOINT []
SHELL ["/bin/bash", "-o", "pipefail", "-c"]
RUN mkdir -p /var/lib/oma-bench && tar --sort=name --format=gnu --numeric-owner --mtime=@0 -cf - -C /usr/share omarchy | sha256sum > /var/lib/oma-bench/share.sha256
RUN <<'SEED_PROJECT'
set -eu
mkdir -p '/home/omarchy/src/compose-profile-plan'
cd '/home/omarchy/src/compose-profile-plan'
cat > engine.py <<'FILE_EOF'
def transform(config):
    return sorted(config["services"])
FILE_EOF
cat > tool.py <<'FILE_EOF'
import json
from pathlib import Path
import sys

from engine import transform


def main():
    payload = json.loads(Path(sys.argv[1]).read_text() if sys.argv[1:] else sys.stdin.read())
    try:
        result = transform(payload)
    except (ValueError, KeyError) as error:
        print(error, file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
FILE_EOF
cat > example.json <<'FILE_EOF'
{
  "profiles": [
    "gpu"
  ],
  "services": {
    "z": {},
    "b": {},
    "a": {
      "profiles": [
        "gpu",
        "test"
      ],
      "depends_on": [
        "b"
      ]
    },
    "x": {
      "profiles": [
        "cpu"
      ],
      "depends_on": [
        "missing"
      ]
    }
  }
}
FILE_EOF

chown -R omarchy:omarchy '/home/omarchy/src/compose-profile-plan'
SEED_PROJECT
WORKDIR /home/omarchy
