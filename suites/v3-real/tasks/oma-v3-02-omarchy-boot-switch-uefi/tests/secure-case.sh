#!/bin/bash
set -euo pipefail
ROOT=/home/omarchy/omarchy-boot-repo
SCRIPT=$ROOT/bin/omarchy-security-secure-boot
test_dir=$(mktemp -d)
trap 'rm -rf "$test_dir"' EXIT
stub_bin=/tests/secure-bin
fail() { echo "$*" >&2; exit 1; }
pass() { echo "$*"; }
write_efivar() {
  local root=$1 name=$2 val=$3
  local dir="$root/sys/firmware/efi/efivars"
  mkdir -p "$dir"
  if [[ $val == "0" ]]; then
    printf '\x06\x00\x00\x00\x00' >"$dir/$name-8be4df61-93ca-11d2-aa0d-00e098032b8c"
  else
    printf '\x06\x00\x00\x00\x01' >"$dir/$name-8be4df61-93ca-11d2-aa0d-00e098032b8c"
  fi
}

run_case() {
  local name=$1
  shift
  local root="$test_dir/$name/root"
  mkdir -p "$root/var/lib/omarchy/boot" "$root/sys/class/dmi/id" "$root/proc/sys/kernel/random" "$root/dev/disk/by-partuuid"
  : >"$root/dev/disk/by-partuuid/0ef67b06-aa10-4244-8f36-f9ea6bc51d10"
  echo "boot-id-1" >"$root/proc/sys/kernel/random/boot_id"
  : >"$test_dir/$name.calls"
  rm -f "$test_dir/$name.idx"

  OMARCHY_SECURE_BOOT_TEST_ROOT="$root" \
    OMARCHY_SYS_ROOT="$root/sys" \
    CALL_LOG="$test_dir/$name.calls" \
    GUM_CONFIRM_IDX_FILE="$test_dir/$name.idx" \
    PATH="$stub_bin:$ROOT/bin:$PATH" \
    env "$@" bash "$SCRIPT"
}


root="$test_dir/device/root"
write_efivar "$root" SecureBoot "$1"
write_efivar "$root" SetupMode "$2"
run_case device FAKE_STATUS_MODE=ca-enrolled FAKE_CONFIRM_ANSWERS="yes,$3" >/dev/null
cat "$test_dir/device.calls"
