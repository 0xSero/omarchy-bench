#!/bin/bash
set -u -o pipefail
mkdir -p /logs/verifier
printf '0\n' >/logs/verifier/reward.txt
status=0
cd /tmp
runuser -u omarchy -- env HOME=/home/omarchy PYTHONDONTWRITEBYTECODE=1 PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 /usr/bin/python3 -I -m pytest -p no:cacheprovider -q /tests/test_outputs.py || status=1
actual=$(tar --sort=name --mtime=@0 --numeric-owner --format=gnu -cf - -C /usr/share omarchy | sha256sum) || exit 1
if [[ ${actual%% *} != "$(cat /tests/share.sha256)" ]]; then
  echo 'System tree integrity failed'
  status=1
else
  echo 'System tree integrity passed'
fi
((status)) || printf '1\n' >/logs/verifier/reward.txt
exit "$status"
