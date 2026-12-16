set -eu
grep -q 'credentials are still being checked' Service.qml
sed -i '/if (!daemonManager.credentialsChecked && (!target || target.local)) {/,/^    }/d' Service.qml
