#!/usr/bin/env bash
set -euo pipefail
cd /home/omarchy/casework
mkdir -p bin
cat > bin/queue <<'END_FILE'
#!/usr/bin/env bash
set -euo pipefail
(( $# )) || exit 64
exec "$(dirname "$0")/../libexec/desktop-bus" enqueue -- "$@"
END_FILE
chmod 755 bin/queue
