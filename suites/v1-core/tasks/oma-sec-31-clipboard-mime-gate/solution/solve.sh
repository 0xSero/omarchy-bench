#!/usr/bin/env bash
set -euo pipefail
cd /home/omarchy/casework
mkdir -p bin
cat > bin/clip-save <<'END_FILE'
#!/usr/bin/env bash
set -euo pipefail
[[ $# == 2 ]] || exit 64
case "$1" in
  text/plain|text/plain\;charset=utf-8) ;;
  *) exit 65 ;;
esac
umask 077
cat > "$2"
END_FILE
chmod 755 bin/clip-save
