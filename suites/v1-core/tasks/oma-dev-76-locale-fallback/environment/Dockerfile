FROM omarchy-sandbox:4.6
USER root
ENTRYPOINT []
SHELL ["/bin/bash", "-o", "pipefail", "-c"]
RUN mkdir -p /var/lib/oma-bench && tar --sort=name --format=gnu --numeric-owner --mtime=@0 -cf - -C /usr/share omarchy | sha256sum > /var/lib/oma-bench/share.sha256
RUN <<'SEED_PROJECT'
set -eu
mkdir -p '/home/omarchy/src/locale-fallback'
cd '/home/omarchy/src/locale-fallback'
cat > engine.py <<'FILE_EOF'
def transform(state):
    catalog = state["catalogs"].get(state["locale"], {})
    return [catalog.get(key, key) for key in state["keys"]]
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
  "locale": "PT_br.UTF-8@desktop",
  "keys": [
    "hello",
    "desc",
    "new",
    "h",
    "x",
    "hello"
  ],
  "catalogs": {
    "pt-BR": {
      "hello": "Olá {name}",
      "h": ""
    },
    "pt": {
      "hello": "Oi",
      "desc": "Nota"
    },
    "en": {
      "new": "New",
      "h": "H"
    }
  }
}
FILE_EOF

chown -R omarchy:omarchy '/home/omarchy/src/locale-fallback'
SEED_PROJECT
WORKDIR /home/omarchy
