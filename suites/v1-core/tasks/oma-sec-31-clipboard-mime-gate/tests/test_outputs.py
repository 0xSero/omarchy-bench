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


def test_byte_fidelity_and_gate(tmp_path):
    dest = tmp_path / "-clipboard $()"
    data = b"-n $() ; *\x00line\n\n"
    for mime in [
        "text/plain",
        "text/plain;charset=utf-8",
        "text/plainish",
        "text/html",
        "TEXT/PLAIN",
    ]:
        if dest.exists():
            dest.unlink()
        allowed = mime in ("text/plain", "text/plain;charset=utf-8")
        if not allowed:
            dest.write_bytes(b"keep")
        p = subprocess.run(
            [ROOT / "bin/clip-save", mime, dest],
            input=data,
            capture_output=True,
            umask=0,
        )
        assert (p.returncode == 0) == allowed and not p.stdout and data not in p.stderr
        assert dest.read_bytes() == (data if allowed else b"keep")
        if allowed:
            assert stat.S_IMODE(dest.stat().st_mode) == 0o600
