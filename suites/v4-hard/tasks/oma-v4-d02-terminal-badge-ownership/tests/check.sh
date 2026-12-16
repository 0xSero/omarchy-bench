#!/usr/bin/env bash
set -euo pipefail
stage=$(mktemp -d)
trap 'rm -rf "$stage"' EXIT
export HOME="$stage/home" XDG_RUNTIME_DIR="$stage/runtime" XDG_CONFIG_HOME="$stage/config" PYTHONDONTWRITEBYTECODE=1 TZ=UTC
mkdir -m 700 -p "$HOME" "$XDG_RUNTIME_DIR" "$XDG_CONFIG_HOME" "$stage/project"
cp -R /home/omarchy/project/. "$stage/project/"
cd "$stage/project"
cp -R /tests/upstream/. ./
cp /tests/clients.mjs .
node clients.mjs
cp /tests/transport.mjs .
node --import ./transport.mjs tests/opencode-report.test.js
