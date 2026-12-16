FROM omarchy-sandbox:4.6
USER root
ENTRYPOINT []
SHELL ["/bin/bash", "-o", "pipefail", "-c"]
RUN mkdir -p /var/lib/oma-bench && tar --sort=name --format=gnu --numeric-owner --mtime=@0 -cf - -C /usr/share omarchy | sha256sum > /var/lib/oma-bench/share.sha256
RUN <<'SEED_PROJECT'
set -eu
mkdir -p '/home/omarchy/src/picker-backport'
cd '/home/omarchy/src/picker-backport'
cat > picker.py <<'FILE_EOF'
def export(names):
    return "\n".join(sorted(names))
FILE_EOF
cat > README.md <<'FILE_EOF'
Picker export for the keyboard file chooser.
The release branch omits hidden names.
FILE_EOF

git init -q -b release
git config user.name "Release Fixture"
git config user.email "fixture@localhost"
git add .
git commit -qm "Initial picker export"
git checkout -qb upstream-json
cat > picker.py <<'UPSTREAM'
import json


def export(names):
    return json.dumps([{"name": name} for name in sorted(names)], ensure_ascii=False)
UPSTREAM
cat > export.py <<'UPSTREAM'
import sys
from picker import export

print(export(sys.argv[1:]))
UPSTREAM
git add picker.py export.py
git commit -qm "Support structured picker export"
git checkout -q release
cat > picker.py <<'RELEASE'
def export(names):
    return "\n".join(sorted((n for n in names if not n.startswith(".")), key=str.casefold))
RELEASE
git add picker.py
git commit -qm "Hide dot entries and keep casefolded display order"
git tag release-base
git rev-parse release-base upstream-json > /var/lib/oma-bench/picker-refs

chown -R omarchy:omarchy '/home/omarchy/src/picker-backport'
SEED_PROJECT
WORKDIR /home/omarchy
