#!/bin/bash
set -euo pipefail
export XDG_RUNTIME_DIR=$(mktemp -d)
trap 'rm -rf "$XDG_RUNTIME_DIR"' EXIT
export QT_QUICK_BACKEND=software QT_QPA_PLATFORM=offscreen
python3 -m pytest -q -p no:cacheprovider /tests/fixtures/test_callback.py
bash /tests/fixtures/test-quickshell.sh
