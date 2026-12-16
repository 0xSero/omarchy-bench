#!/bin/bash
set -eu
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cd /home/omarchy/uwsm
meson setup "$work/build" --prefix="$work/install" -Dman-pages=disabled -Duuctl=enabled >/dev/null
meson install -C "$work/build" >/dev/null
cd "$work"
export UWSM_PREFIX="$work/install"
python -m pytest -q -p no:cacheprovider /tests/behavior.py
