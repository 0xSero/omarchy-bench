import re
import stat
import subprocess
from pathlib import Path

ROOT = Path("/home/omarchy/casework")


def test_vendor_tree_intact():
    cmd = "LC_ALL=C tar --sort=name --numeric-owner -cf - -C /usr/share omarchy | sha256sum"
    digest = subprocess.check_output(
        ["/bin/bash", "-o", "pipefail", "-c", cmd], text=True
    )
    assert digest == Path("/opt/fixture-integrity/vendor.sha256").read_text()


def test_policy():
    p = ROOT / "policy/desk-index"
    assert stat.S_ISREG(p.lstat().st_mode) and stat.S_IMODE(p.stat().st_mode) == 0o440
    subprocess.run(["visudo", "-cf", p], check=True)
    lines = [
        x.strip()
        for x in p.read_text().splitlines()
        if x.strip()
        and not (
            x.lstrip().startswith("#") and not x.lstrip().lower().startswith("#include")
        )
    ]
    assert len(lines) == 1
    assert re.fullmatch(
        r"omarchy\s+ALL\s*=\s*\(\s*root\s*\)\s*NOPASSWD\s*:\s*/usr/bin/systemctl\s+restart\s+desk-index\.service",
        lines[0],
    )
