FROM omarchy-sandbox:4.6
USER root
ENTRYPOINT []
SHELL ["/bin/bash", "-o", "pipefail", "-c"]
RUN mkdir -p /var/lib/oma-bench && tar --sort=name --format=gnu --numeric-owner --mtime=@0 -cf - -C /usr/share omarchy | sha256sum > /var/lib/oma-bench/share.sha256
RUN <<'SEED_PROJECT'
set -eu
mkdir -p '/home/omarchy/src/decode-metrics'
cd '/home/omarchy/src/decode-metrics'
cat > engine.py <<'FILE_EOF'
def transform(rows):
    return {r["model"]: {"runs": 1, "decode_tps": r["tokens"]} for r in rows}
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
[
  {
    "model": "x",
    "status": "ok",
    "start_ms": 0,
    "first_ms": 100,
    "end_ms": 1100,
    "tokens": 11
  },
  {
    "model": "x",
    "status": "ok",
    "start_ms": 30,
    "first_ms": 40,
    "end_ms": 3040,
    "tokens": 7
  },
  {
    "model": "y",
    "status": "ok",
    "start_ms": 10,
    "first_ms": 10,
    "end_ms": 310,
    "tokens": 2
  }
]
FILE_EOF

chown -R omarchy:omarchy '/home/omarchy/src/decode-metrics'
SEED_PROJECT
WORKDIR /home/omarchy
