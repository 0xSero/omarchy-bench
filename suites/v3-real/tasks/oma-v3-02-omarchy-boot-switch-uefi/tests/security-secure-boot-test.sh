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

# 6. Setup Mode enables Secure Boot and prompts to reboot (with ASUS note)
root="$test_dir/enable-setup/root"
mkdir -p "$root/sys/class/dmi/id"
echo "ASUSTeK COMPUTER INC." >"$root/sys/class/dmi/id/board_vendor"
write_efivar "$root" SecureBoot 0
write_efivar "$root" SetupMode 1
out=$(run_case enable-setup FAKE_CONFIRM_ANSWERS=yes,yes)
grep -qx "omarchy-boot-secure enable --yes" "$test_dir/enable-setup.calls" ||
  fail "Setup Mode runs omarchy-boot-secure enable --yes"
grep -q "Windows UEFI Mode" <<<"$out" ||
  fail "ASUS board receives post-enroll Windows UEFI Mode note"
grep -qx "omarchy-provision-next-boot add omarchy-setup-security-secure-boot-resume" "$test_dir/enable-setup.calls" ||
  fail "Setup Mode enable queues the setup to reopen after the reboot"
grep -qx "omarchy-system reboot" "$test_dir/enable-setup.calls" ||
  fail "post-enroll confirm reboots"
pass "Setup Mode enables Secure Boot and handles ASUS post-enroll note"

# 7. Already-enrolled CA (without local sbctl keys) and existing sbctl keys skip UEFI Setup Mode
root="$test_dir/enable-ca-enrolled/root"
write_efivar "$root" SecureBoot 0
write_efivar "$root" SetupMode 0
out=$(run_case enable-ca-enrolled FAKE_STATUS_MODE=ca-enrolled FAKE_CONFIRM_ANSWERS=yes,yes)
grep -q "already enrolled in firmware" <<<"$out" ||
  fail "already-enrolled CA notes firmware trust without asking to clear keys"
! grep -q "Enter UEFI Setup Mode" <<<"$out" ||
  fail "already-enrolled CA must not send user through UEFI key reset"
grep -qx "omarchy-boot-secure enable --yes" "$test_dir/enable-ca-enrolled.calls" ||
  fail "already-enrolled CA proceeds directly to enable"
grep -q "Reboot into UEFI settings and set Secure Boot to Enabled" <<<"$out" ||
  fail "User Mode re-enable with SecureBoot=0 instructs rebooting into UEFI settings"
grep -qx "omarchy-system firmware" "$test_dir/enable-ca-enrolled.calls" ||
  fail "User Mode re-enable with SecureBoot=0 reboots into UEFI firmware"

root="$test_dir/enable-ca-enrolled-sbon/root"
write_efivar "$root" SecureBoot 1
write_efivar "$root" SetupMode 0
out=$(run_case enable-ca-enrolled-sbon FAKE_STATUS_MODE=ca-enrolled FAKE_CONFIRM_ANSWERS=yes,yes)
grep -qx "omarchy-system reboot" "$test_dir/enable-ca-enrolled-sbon.calls" ||
  fail "User Mode enable with SecureBoot=1 already on uses a normal reboot"

