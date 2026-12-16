import hashlib
import json
import subprocess
from pathlib import Path

ROOT = Path("/home/omarchy/casework")


def test_vendor_tree_intact():
    cmd = "LC_ALL=C tar --sort=name --numeric-owner -cf - -C /usr/share omarchy | sha256sum"
    digest = subprocess.check_output(
        ["/bin/bash", "-o", "pipefail", "-c", cmd], text=True
    )
    assert digest == Path("/opt/fixture-integrity/vendor.sha256").read_text()


def test_observed_jobs_and_digests(tmp_path):
    def audit(d, approval):
        return json.loads(subprocess.check_output([ROOT / "bin/audit", d, approval]))

    assert audit(ROOT / "daily", ROOT / "approved.json") == dict(
        missing=["desk-scrub"], changed=["desk-metrics"], unknown=["local-job"]
    )
    folder = tmp_path / "daily"
    folder.mkdir()
    contents = b"# inert"
    for name, mode in [
        ("approved", 0o100),
        ("changed", 0o010),
        ("unexpected", 0o001),
        ("quiet", 0o644),
        ("old.bak", 0o755),
    ]:
        f = folder / name
        f.write_bytes(contents)
        f.chmod(mode | 0o400)
    (folder / "sym").symlink_to(folder / "approved")
    (folder / "subdir").mkdir()
    digest = hashlib.sha256(contents).hexdigest()
    a = tmp_path / "approval.json"
    a.write_text(
        json.dumps(
            {"approved": digest, "quiet": digest, "changed": "f" * 64, "sym": digest}
        )
    )
    assert audit(folder, a) == dict(
        missing=["quiet", "sym"], changed=["changed"], unknown=["unexpected"]
    )
    assert (folder / "sym").is_symlink() and (
        folder / "changed"
    ).read_bytes() == contents
