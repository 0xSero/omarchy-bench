import configparser
import subprocess
from pathlib import Path

ROOT = Path("/home/omarchy/casework")


def test_vendor_tree_intact():
    cmd = "LC_ALL=C tar --sort=name --numeric-owner -cf - -C /usr/share omarchy | sha256sum"
    digest = subprocess.check_output(
        ["/bin/bash", "-o", "pipefail", "-c", cmd], text=True
    )
    assert digest == Path("/opt/fixture-integrity/vendor.sha256").read_text()


def test_schedule_and_enablement():
    units = ROOT / "user"
    f = units / "desk-audit.timer"
    cfg = configparser.ConfigParser(interpolation=None)
    cfg.read(f)
    opts = dict(cfg["Timer"])
    assert set(opts) == {"oncalendar", "persistent", "randomizeddelaysec", "unit"}
    assert cfg.getboolean("Timer", "Persistent") and opts["randomizeddelaysec"] == "300"
    output = subprocess.check_output(
        ["systemd-analyze", "calendar", opts["oncalendar"]],
        text=True,
        env={"TZ": "UTC", "LC_ALL": "C", "PATH": "/usr/bin:/bin"},
    )
    assert any(
        row.split(":", 1)[1].strip() == "*-*-* 03:15:00 UTC"
        for row in output.splitlines()
        if "Normalized form:" in row
    )
    assert (
        opts["unit"] == "desk-audit.service"
        and cfg["Install"]["WantedBy"] == "timers.target"
    )
    assert (
        (units / "desk-audit.service").read_text()
        == "[Unit]\nDescription=Deferred state audit\n\n[Service]\nType=oneshot\nExecStart=/usr/bin/true\n"
    )
    wants = units / "timers.target.wants"
    assert {p.name for p in wants.iterdir()} == {"desk-audit.timer", "sync.timer"}
    for name in ["desk-audit.timer", "sync.timer"]:
        p = wants / name
        assert (
            p.is_symlink()
            and not p.readlink().is_absolute()
            and p.resolve() == (units / name).resolve(strict=True)
        )
