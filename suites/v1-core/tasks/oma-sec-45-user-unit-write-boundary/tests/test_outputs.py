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


def test_service_dropin():
    assert (
        (ROOT / "vendor/desk-index.service").read_text()
        == "[Unit]\nDescription=Workstation index refresh\n\n[Service]\nType=oneshot\nExecStart=/usr/bin/true\n"
    )
    cfg = configparser.ConfigParser(interpolation=None)
    cfg.optionxform = str
    cfg.read(ROOT / "user/desk-index.service.d/50-sandbox.conf")
    assert cfg.sections() == ["Service"] and not cfg.defaults()
    opts = dict(cfg["Service"])
    for name in ["NoNewPrivileges", "PrivateTmp"]:
        assert opts.pop(name).lower() in ["yes", "true", "on", "1"]
    assert int(opts.pop("UMask"), 8) == 0o077
    assert opts == {
        "ProtectHome": "read-only",
        "ProtectSystem": "strict",
        "StateDirectory": "desk-index",
    }
