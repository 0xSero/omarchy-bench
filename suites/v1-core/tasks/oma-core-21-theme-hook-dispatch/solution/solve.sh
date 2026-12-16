#!/usr/bin/env bash
set -euo pipefail
if (( EUID == 0 )); then
  exec runuser -u omarchy -- bash -s < "$0"
fi
export HOME=/home/omarchy
cd "$HOME"
mkdir -p .config/omarchy/hooks/theme-set.d
cat > .config/omarchy/hooks/theme-set.d/50-notebook <<'END_FILE'
#!/usr/bin/env bash
set -eu
mkdir -p "$HOME/.local/state/notebook"
printf '%s\n' "$1" > "$HOME/.local/state/notebook/theme"
END_FILE
chmod +x .config/omarchy/hooks/theme-set.d/50-notebook
rm -f .config/omarchy/hooks/theme-set.d/50-notebook.sample
