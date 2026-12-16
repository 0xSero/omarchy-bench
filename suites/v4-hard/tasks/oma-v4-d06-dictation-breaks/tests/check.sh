#!/usr/bin/env bash
set -euo pipefail
stage=$(mktemp -d)
trap 'rm -rf "$stage"' EXIT
export HOME="$stage/home" XDG_RUNTIME_DIR="$stage/runtime" XDG_CONFIG_HOME="$stage/config" PYTHONDONTWRITEBYTECODE=1 TZ=UTC
mkdir -m 700 -p "$HOME" "$XDG_RUNTIME_DIR" "$XDG_CONFIG_HOME" "$stage/project"
cp -R /home/omarchy/project/. "$stage/project/"
cd "$stage/project"
cp -R /tests/upstream/. ./
python3 -m unittest -q tests.test_text_processing_languages tests.test_text_injector_injection.SpokenPunctuationPreprocessingTests.test_french_punctuation_and_formatting
cp /tests/sequence.py .
python3 sequence.py
