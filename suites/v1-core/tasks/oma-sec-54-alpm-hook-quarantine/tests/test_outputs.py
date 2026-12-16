import hashlib
import json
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


def test_mask_and_preserved_files():
    local = ROOT / "etc/pacman.d/hooks"
    p = local / "80-desk-cache.hook"
    assert p.is_symlink() and str(p.readlink()) == "/dev/null"
    assert (
        (ROOT / "usr/share/libalpm/hooks/80-desk-cache.hook").read_text()
        == "[Trigger]\nOperation = Upgrade\nType = Package\nTarget = omarchy\n\n[Action]\nDescription = Refresh desktop cache\nWhen = PostTransaction\nExec = /usr/bin/true\n"
    )
    assert (
        (local / "95-kernel.hook").read_text()
        == "[Trigger]\nOperation = Upgrade\nType = Package\nTarget = linux\n\n[Action]\nDescription = Record kernel transaction\nWhen = PostTransaction\nExec = /usr/bin/true\n"
    )
    assert {p.name for p in local.iterdir()} == {"80-desk-cache.hook", "95-kernel.hook"}


def test_evidence():
    p = ROOT / "evidence/80-desk-cache.hook.original"
    assert stat.S_ISREG(p.lstat().st_mode) and stat.S_IMODE(p.stat().st_mode) == 0o600
    assert (
        p.read_text()
        == "[Trigger]\nOperation = Upgrade\nType = Package\nTarget = omarchy\n\n[Action]\nDescription = Unreviewed local override\nWhen = PostTransaction\nExec = /usr/bin/true\n"
    )
    assert json.loads((ROOT / "decision.json").read_text()) == dict(
        hook="80-desk-cache.hook",
        effective="masked",
        evidence_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),
    )
