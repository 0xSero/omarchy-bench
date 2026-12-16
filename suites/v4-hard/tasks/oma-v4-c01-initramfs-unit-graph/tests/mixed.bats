#!/usr/bin/env bats
# SPDX-License-Identifier: GPL-2.0-only

bats_load_library 'bats-assert'
bats_load_library 'bats-support'

setup() {
    source 'functions'
    source 'install/systemd'
    _d_units="$BATS_TEST_TMPDIR/units"
    mkdir -p "$_d_units"

    # shellcheck disable=SC2329
    type() {
        if [[ "$1" == '-P' ]]; then
            printf '%s\n' "$2" >> "$_d_units/lookups"
            if [[ -f "$_d_units/$2" ]]; then
                printf '%s\n' "$_d_units/$2"
                return
            fi
        fi
        builtin type "$@"
    }

    # shellcheck disable=SC2329
    add_file() {
        printf '%s\n' "${1##*/}"
    }
}

@test "an error-handler loop keeps sibling executables and concrete sockets" {
    printf '[Unit]\nBindsTo=stage.socket skip@%%i.service\nOnFailure=recover.service\n' > "$_d_units/start.service"
    printf '[Unit]\nRequires=start.service\n' > "$_d_units/stage.socket"
    printf '[Unit]\nOnSuccess=done.service\nRequires=dev-foo.device\n' > "$_d_units/recover.service"
    printf '[Service]\nExecStart=:/bin/echo complete\nExecStart=-/bin/false\n' > "$_d_units/done.service"
    add_binary() { printf 'binary %s\n' "$1"; }
    FUNCNEST=48 run add_systemd_unit start.service
    assert_success
    assert_output $'start.service\nstage.socket\nrecover.service\ndone.service\nbinary /bin/echo'
    run grep -E '(%|[.]device$)' "$_d_units/lookups"
    assert_failure 1
}
