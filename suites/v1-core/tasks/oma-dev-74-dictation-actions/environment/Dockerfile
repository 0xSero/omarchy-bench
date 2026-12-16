FROM omarchy-sandbox:4.6
USER root
ENTRYPOINT []
SHELL ["/bin/bash", "-o", "pipefail", "-c"]
RUN mkdir -p /var/lib/oma-bench && tar --sort=name --format=gnu --numeric-owner --mtime=@0 -cf - -C /usr/share omarchy | sha256sum > /var/lib/oma-bench/share.sha256
RUN <<'SEED_PROJECT'
set -eu
mkdir -p '/home/omarchy/src/dictation-actions'
cd '/home/omarchy/src/dictation-actions'
cat > engine.py <<'FILE_EOF'
def transform(records):
    return {"items": [" ".join(r["text"] for r in records)]}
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
    "type": "word",
    "text": "um"
  },
  {
    "type": "word",
    "text": "call"
  },
  {
    "type": "word",
    "text": "Tim"
  },
  {
    "type": "command",
    "text": "scratch"
  },
  {
    "type": "word",
    "text": "Kim"
  },
  {
    "type": "command",
    "text": "next"
  },
  {
    "type": "literal",
    "text": "um next"
  },
  {
    "type": "command",
    "text": "finish"
  },
  {
    "type": "word",
    "text": "skip"
  }
]
FILE_EOF

chown -R omarchy:omarchy '/home/omarchy/src/dictation-actions'
SEED_PROJECT
WORKDIR /home/omarchy
