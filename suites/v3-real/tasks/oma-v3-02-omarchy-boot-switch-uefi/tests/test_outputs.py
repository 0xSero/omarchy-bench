import os
import subprocess

import pytest


def run(suite, *args, **env):
    result = subprocess.run(["bash", "/tests/" + suite, *args], env=dict(os.environ, **env),
                            capture_output=True, text=True, timeout=15)
    assert result.returncode == 0, result.stdout + result.stderr
    return result.stdout


def switch(*args, **env):
    return run("boot-switch-revert-test.sh", *args, **env)


def test_restores_only_owned_esp_files():
    switch("revert")


def test_promotion_preserves_live_firmware_order():
    output = switch("confirm", REQUIRED="000C")
    assert "exit=0 phase=promoted" in output
    assert [s[8:].upper() for s in output.splitlines() if s.startswith("written ")] == ["000C,00AB,0002"]


def test_missing_required_entry_never_writes_or_promotes():
    output = switch("confirm", REQUIRED="BAD0")
    assert "phase=trial" in output and "exit=0" not in output and "attempt" not in output


def test_firmware_fallback_restores_saved_order():
    output = switch("rollback", REQUIRED="000C", SAVED_ORDER="AFFF,0002,B001,00AB,DEAD")
    assert "phase=trial-failed" in output and "written 0002,00AB" in output


@pytest.mark.parametrize("table", ["dos", "mac", "", "unreadable"])
def test_unsupported_or_unreadable_table(table):
    assert "GPT" in switch("layout", "vfat /dev/vda1", PTTYPE=table)


@pytest.mark.parametrize("source", ["/dev/vda1", "/dev/vda1[/esp]"])
def test_single_gpt_esp(source):
    text = switch("layout", "vfat " + source, PTTYPE="gpt")
    assert "GPT" not in text and "isn't mounted" not in text


def test_stacked_mounts_are_ambiguous():
    assert "isn't mounted" in switch("layout", "autofs systemd-1\nvfat /dev/vda1", PTTYPE="gpt")


def test_upstream_secure_boot_setup_and_user_modes():
    run("security-secure-boot-test.sh")


@pytest.mark.parametrize("secure,setup,consent,action", [
    ("0", "0", "no", None), ("0", "0", "yes", "firmware"),
    ("1", "0", "yes", "reboot"), ("0", "1", "yes", "reboot"),
])
def test_final_restart_decision(secure, setup, consent, action):
    log = run("secure-case.sh", secure, setup, consent)
    assert "omarchy-boot-secure enable --yes" in log
    requests = [s for s in log.splitlines() if s.startswith("omarchy-system ")]
    assert requests == ([f"omarchy-system {action}"] if action else [])
