#!/usr/bin/env bash
set -euo pipefail
stage=$(mktemp -d)
trap 'rm -rf "$stage"' EXIT
export HOME="$stage/home" XDG_RUNTIME_DIR="$stage/runtime" XDG_CONFIG_HOME="$stage/config" PYTHONDONTWRITEBYTECODE=1 TZ=UTC
mkdir -m 700 -p "$HOME" "$XDG_RUNTIME_DIR" "$XDG_CONFIG_HOME" "$stage/project"
cp -R /home/omarchy/project/. "$stage/project/"
cd "$stage/project"
cp -R /tests/upstream/. ./
# Wire synthetic compositor events into a private copy of the real widget.
python3 - <<'PYTHON'
from pathlib import Path
p = Path('Spaces.qml')
s = p.read_text()
p.write_text(s.replace('Hyprland.workspaces.values', 'harness.workspaces'))
PYTHON
cp /tests/offscreen.qml .
QT_FORCE_STDERR_LOGGING=1 QT_QPA_PLATFORM=offscreen timeout 10 qml6 offscreen.qml 2>&1 | tee "$stage/offscreen.log"
grep -q MODEL_PASS "$stage/offscreen.log"
ln -s /usr/share/omarchy/shell/Commons .
ln -s /usr/share/omarchy/shell/Ui .
# Real layer-shell windows need a Wayland backend. Sway renders only to RAM.
export WLR_BACKENDS=headless WLR_RENDERER=pixman WLR_LIBINPUT_NO_DEVICES=1
echo 'output * resolution 1280x800' > "$stage/sway.conf"
install -m 755 "$(command -v sway)" "$stage/sway"
"$stage/sway" -c "$stage/sway.conf" > "$stage/sway.log" 2>&1 &
compositor=$!
trap 'kill "$compositor" 2>/dev/null || true; wait "$compositor" || true; rm -rf "$stage"' EXIT
for n in {1..100}; do
    for socket in "$XDG_RUNTIME_DIR"/wayland-*; do
        if [[ -S "$socket" ]]; then export WAYLAND_DISPLAY="${socket##*/}"; break 2; fi
    done
    kill -0 "$compositor" 2>/dev/null || { cat "$stage/sway.log"; exit 1; }
    sleep 0.05
done
: "${WAYLAND_DISPLAY:?headless compositor did not start}"
export QT_QPA_PLATFORM=wayland QT_QUICK_BACKEND=software QS_DISABLE_CRASH_HANDLER=1
cp /tests/shell.qml .
timeout 18 quickshell --no-color --path "$PWD/shell.qml" > "$stage/qt.log" 2>&1 || { cat "$stage/qt.log"; exit 1; }
cat "$stage/qt.log"
grep -q 'BENCH_PASS' "$stage/qt.log"
node tests/model.test.js
