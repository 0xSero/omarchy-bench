#!/usr/bin/env bash
set -u
mkdir -p /logs/verifier || exit 1
echo 0 > /logs/verifier/reward.txt || exit 1
/tests/release-diagnostic.sh || exit 1
export PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 PYTHONDONTWRITEBYTECODE=1
if python3 -m pytest -q -rP -p no:cacheprovider /tests; then
  echo 1 > /logs/verifier/reward.txt
else
  exit 1
fi
