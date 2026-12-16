#!/usr/bin/env bash
set -euo pipefail
cd /home/omarchy/casework
mkdir -p bin
cat > bin/preview <<'END_FILE'
#!/usr/bin/env bash
set -euo pipefail
spool=$(mktemp -- "$TMPDIR/preview.XXXXXXXX")
trap 'rm -f -- "$spool"' EXIT
cat > "$spool"
"$1" "$spool"
END_FILE
chmod 755 bin/preview
