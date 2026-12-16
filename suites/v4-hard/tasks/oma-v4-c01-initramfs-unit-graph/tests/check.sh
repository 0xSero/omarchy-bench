#!/usr/bin/env bash
set -euo pipefail
/opt/bats/bats-core/bin/bats --formatter tap /tests/upstream.bats /tests/mixed.bats
