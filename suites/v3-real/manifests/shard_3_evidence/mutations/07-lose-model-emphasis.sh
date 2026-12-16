set -eu
grep -Fq 'r.open || r.strong ? root.ink' Panel.qml
sed -i 's/r.open || r.strong ? root.ink/r.open ? root.ink/' Panel.qml
