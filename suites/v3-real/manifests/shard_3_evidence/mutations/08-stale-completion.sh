set -eu
p=SpotifyConnectManager.qml
grep -q 'queuedControls = \[\]; controlGeneration++' "$p"
sed -i 's/queuedControls = \[\]; controlGeneration++/queuedControls = []/' "$p"
