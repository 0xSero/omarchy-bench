#!/usr/bin/env bash
set -euo pipefail
cd /home/omarchy/casework
mkdir -p bin
cat > bin/enroll <<'END_FILE'
#!/usr/bin/env bash
set -euo pipefail
stage=$(mktemp -- "$1/.enroll.XXXXXXXX")
trap 'rm -f -- "$stage"' EXIT
cat > "$stage"
ln -T -- "$stage" "$1/session.key"
END_FILE
chmod 755 bin/enroll
