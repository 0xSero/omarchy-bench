#!/bin/bash
set -euo pipefail
snap=$1
app=$2
src=/home/omarchy/omarchy-local-ai
mkdir -p "$app/bin"
cp -r /usr/share/omarchy/shell/{Commons,Ui} "$app/"
# The offscreen Qt platform has no Wayland layer shell. Substitute its window
# boundary with the upstream panel-test item and run the real plugin inside.
cp /tests/fixtures/HeadlessKeyboardPanel.qml "$app/Ui/KeyboardPanel.qml"
cp /tests/fixtures/Ownership.qml "$app/shell.qml"
cp "$src/"{Panel.qml,Model.js,Logos.js,FullScreen.qml,hf.svg} "$app/"
cp -r "$src/agents" "$app/"
cp "$snap" "$app/snapshot.json"
cat > "$app/bin/omarchy-local-ai" <<'SH'
#!/bin/bash
[[ $1 == snapshot ]] || exit 1
cat "${0%/bin/*}/snapshot.json"
SH
chmod +x "$app/bin/omarchy-local-ai"
rc=0
env -u WAYLAND_DISPLAY -u DISPLAY timeout 15 quickshell --no-color -p "$app" > "$app/output" 2>&1 || rc=$?
cat "$app/output"
[[ $rc == 0 ]]
grep -q OWNERSHIP_PASS "$app/output"
