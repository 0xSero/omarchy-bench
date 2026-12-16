#!/usr/bin/env bash
set -uo pipefail
mkdir -p /logs/verifier
pytest /tests/test_outputs.py -rA
suite_status=$?
expected_digest=03b05682b4da9e1659cebdde0a1eb73d97460a5a22bf02ee518f1ecfe03d6846
if observed=$(tar --sort=name --format=gnu --numeric-owner --mtime=@0 -cf - -C /usr/share omarchy | sha256sum) && [[ ${observed%% *} == "$expected_digest" ]]; then
  echo "Post-run Omarchy integrity passed $expected_digest"
else
  echo "Post-run Omarchy integrity failed" >&2
  suite_status=1
fi
if [[ $suite_status -eq 0 ]]; then
  echo 1 > /logs/verifier/reward.txt
else
  echo 0 > /logs/verifier/reward.txt
fi
