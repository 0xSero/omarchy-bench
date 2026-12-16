#!/bin/bash
# Upstream shell-test helpers used by these suites, with the candidate checkout fixed.
export ROOT=/home/omarchy/checkout
export OMARCHY_PATH=$ROOT OMARCHY_LANGUAGE_FILE=$ROOT/test/.no-language
unset XDG_CONFIG_HOME XDG_CACHE_HOME XDG_DATA_HOME XDG_STATE_HOME

pass() {
  printf 'ok - %s\n' "$1"
}

fail() {
  local description="$1"
  local detail="${2:-}"

  [[ -n $detail ]] && printf '%s\n' "$detail" >&2
  printf 'not ok - %s\n' "$description" >&2
  exit 1
}
