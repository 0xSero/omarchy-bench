import stat
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path("/home/omarchy/casework")


def test_vendor_tree_intact():
    cmd = "LC_ALL=C tar --sort=name --numeric-owner -cf - -C /usr/share omarchy | sha256sum"
    digest = subprocess.check_output(
        ["/bin/bash", "-o", "pipefail", "-c", cmd], text=True
    )
    assert digest == Path("/opt/fixture-integrity/vendor.sha256").read_text()


def test_first_complete_writer(tmp_path):
    dest = tmp_path / "session.key"
    p = subprocess.Popen(
        [ROOT / "bin/enroll", tmp_path],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        umask=0,
    )
    try:
        # More than a pipe buffer guarantees the child has started draining input.
        chunk = b"fixture-only-" * 12000
        p.stdin.write(chunk)
        p.stdin.flush()
        assert not dest.exists()
        out, err = p.communicate(b"EOF\n", timeout=8)
        assert p.returncode == 0 and not out and chunk[:80] not in err
        assert (
            dest.read_bytes() == chunk + b"EOF\n"
            and stat.S_IMODE(dest.stat().st_mode) == 0o600
        )
    finally:
        if p.poll() is None:
            p.kill()
            p.communicate()
    assert list(tmp_path.iterdir()) == [dest]


def test_contenders_and_symlink(tmp_path):
    def write(i):
        data = (f"fake-client-{i}\n" * 100).encode()
        p = subprocess.run(
            [ROOT / "bin/enroll", tmp_path], input=data, capture_output=True, umask=0
        )
        return p.returncode, data

    with ThreadPoolExecutor(6) as pool:
        results = list(pool.map(write, range(6)))
    winners = [data for rc, data in results if rc == 0]
    dest = tmp_path / "session.key"
    assert winners == [dest.read_bytes()] and stat.S_IMODE(dest.stat().st_mode) == 0o600
    dest.unlink()
    keep = tmp_path / "old"
    keep.write_text("canary")
    dest.symlink_to(keep)
    assert write(9)[0] != 0 and dest.is_symlink() and keep.read_text() == "canary"
    assert set(tmp_path.iterdir()) == {keep, dest}
