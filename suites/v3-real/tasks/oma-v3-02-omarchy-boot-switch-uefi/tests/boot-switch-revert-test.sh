#!/bin/bash
set -euo pipefail
ROOT=/home/omarchy/omarchy-boot-repo

export PATH=/tests/boot-bin:$PATH
fail() { echo "$*" >&2; exit 1; }
pass() { echo "$*"; }
test_tmp=$(mktemp -d)
trap 'rm -rf "$test_tmp"' EXIT

awk '
  /^[a-z_]+\(\) \{/ { copying = 1 }
  copying { print }
  /^}/ { copying = 0 }
' "$ROOT/bin/omarchy-boot-switch" >"$test_tmp/functions"

echo 0123456789abcdef0123456789abcdef >"$test_tmp/machine-id"
echo 11111111-1111-1111-1111-111111111111 >"$test_tmp/boot-id"
machine=01234567

run() {
  bash -c '
    set -euo pipefail
    source "$1/functions"
    STORE=$1/store ESP=$1/esp LOADER_PATH="\\EFI\\systemd\\systemd-bootx64.efi" LOADER_LABEL="Omarchy Boot"
    SNAPSHOTS=$1/snapshots MACHINE_ID_FILE=$1/machine-id BOOT_ID_FILE=${BOOT_ID_FILE:-$1/boot-id} FALLBACK=EFI/BOOT/BOOTX64.EFI LOADER_SOURCE=$1/systemd-bootx64.efi
    mkdir -p "$STORE"
    eval "$2"
  ' _ "$test_tmp" "$1"
}

new_esp() {
  rm -rf "$test_tmp/esp" "$test_tmp/store"
  mkdir -p "$test_tmp/esp/EFI/Linux"
}


case "$1" in
  revert)
# Another installation's systemd-boot, there before the switch.
new_esp
mkdir -p "$test_tmp/esp/EFI/systemd" "$test_tmp/esp/loader"
printf 'theirs\n' >"$test_tmp/esp/EFI/systemd/systemd-bootx64.efi"
printf 'default theirs\n' >"$test_tmp/esp/loader/loader.conf"
printf 'theirs\n' >"$test_tmp/esp/EFI/Linux/other-os.efi"
run 'backup_esp
  printf "ours\n" >"$ESP/EFI/systemd/systemd-bootx64.efi"
  printf "default omarchy\n" >"$ESP/loader/loader.conf"
  printf "ours\n" >"$ESP/EFI/Linux/omarchy-'"$machine"'-linux-omarchy-abc.efi"
  # A second staging, after a failed trial, must not back up the switch'"'"'s own files.
  backup_esp
  restore_esp' || fail "the revert restores the ESP"
[[ $(<"$test_tmp/esp/EFI/systemd/systemd-bootx64.efi") == theirs ]] || fail "the other installation's loader comes back"
[[ $(<"$test_tmp/esp/loader/loader.conf") == "default theirs" ]] || fail "the other installation's loader.conf comes back"
[[ ! -e $test_tmp/esp/EFI/Linux/omarchy-$machine-linux-omarchy-abc.efi ]] || fail "this machine's boot images go"
[[ -f $test_tmp/esp/EFI/Linux/other-os.efi ]] || fail "the other installation's boot image stays"
pass "a revert gives another installation back its systemd-boot files"

# Nothing there before: the revert leaves no systemd-boot behind.
new_esp
run 'backup_esp
  mkdir -p "$ESP/EFI/systemd" "$ESP/loader"
  printf "ours\n" >"$ESP/EFI/systemd/systemd-bootx64.efi"
  printf "default omarchy\n" >"$ESP/loader/loader.conf"
  restore_esp' || fail "the revert cleans a fresh ESP"
[[ ! -e $test_tmp/esp/EFI/systemd && ! -e $test_tmp/esp/loader/loader.conf ]] || fail "systemd-boot's files leave an ESP that had none"
pass "a revert takes systemd-boot off an ESP that had none"

# Staging stopped before it backed up the ESP (the command line didn't
# convert): the switch put nothing there, so revert takes nothing away.
new_esp
mkdir -p "$test_tmp/esp/EFI/systemd" "$test_tmp/esp/loader"
printf 'theirs\n' >"$test_tmp/esp/EFI/systemd/systemd-bootx64.efi"
printf 'default theirs\n' >"$test_tmp/esp/loader/loader.conf"
run 'state_set backend limine; restore_esp' || fail "the revert runs before anything was staged"
[[ $(<"$test_tmp/esp/EFI/systemd/systemd-bootx64.efi") == theirs && $(<"$test_tmp/esp/loader/loader.conf") == "default theirs" ]] ||
  fail "another installation's systemd-boot stays when staging stopped early"
pass "a revert after staging stopped early leaves another installation's systemd-boot alone"


    ;;
  layout)
run_gpt_preflight() {
  new_esp
  touch "$test_tmp/systemd-bootx64.efi"
  ESP_MOUNTS=$1 LSBLK_BODY=$2 run '
    BOOT=$ESP PARTITIONS_ERROR="" OMARCHY_PROVISIONING_KEY=$1/no-provisioning-key
    problems=()
    notes=()
    machine_fits() { :; }
    check_cmdline() { :; }
    snapshot_boot() { return 1; }
    df() { printf "Avail\n%d\n" $((10 * 1024 * 1024 * 1024)); }
    findmnt() {
      case $* in
      *"--mountpoint /") printf "btrfs /@\n" ;;
      *"-o FSTYPE,SOURCE --mountpoint $ESP")
        [[ -n $ESP_MOUNTS ]] || return 1
        printf "%s\n" "$ESP_MOUNTS"
        ;;
      *"-o FSTYPE --mountpoint $ESP")
        [[ -n $ESP_MOUNTS ]] || return 1
        awk "{ print \$1 }" <<<"$ESP_MOUNTS"
        ;;
      *) return 1 ;;
      esac
    }
    
    preflight
    printf "%s\n" "${problems[@]}"
  '
}


    run_gpt_preflight "$2" ""
    ;;
  confirm)
    new_esp
    export EFI_LOG="$test_tmp/efi.log"
    : >"$EFI_LOG"
    result=0
    run 'state_set phase trial; state_set loader_entry "$REQUIRED"
      started_by_systemd_boot() { :; }
      boot_current() { echo "$REQUIRED"; }
      live_root() { :; }; omarchy-boot-sync() { :; }
      confirm' || result=$?
    echo "exit=$result phase=$(run 'phase')"
    cat "$EFI_LOG"
    ;;
  rollback)
    new_esp
    export EFI_LOG="$test_tmp/efi.log"
    : >"$EFI_LOG"
    run 'state_set phase promoted; state_set boot_order "$SAVED_ORDER"; state_set loader_entry "$REQUIRED"
      started_by_systemd_boot() { return 1; }
      boot_current() { echo FFFF; }
      confirm'
    echo "phase=$(run 'phase')"
    cat "$EFI_LOG"
    ;;
esac
