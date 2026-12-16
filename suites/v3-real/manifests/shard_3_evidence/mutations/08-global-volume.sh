set -eu
grep -q 'string volumeDeviceKey:' Service.qml
sed -i 's/^  readonly property string volumeDeviceKey:.*/  readonly property string volumeDeviceKey: "global"/' Service.qml
