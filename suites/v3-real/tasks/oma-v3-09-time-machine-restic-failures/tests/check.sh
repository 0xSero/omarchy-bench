#!/bin/bash
set -euo pipefail
export XDG_RUNTIME_DIR=$(mktemp -d)
trap 'rm -rf "$XDG_RUNTIME_DIR"' EXIT
export GOMAXPROCS=2 XDG_CACHE_HOME="$XDG_RUNTIME_DIR/cache"
restic version
bash /tests/fixtures/run-tests.sh
bash /tests/fixtures/early-and-retention.sh
