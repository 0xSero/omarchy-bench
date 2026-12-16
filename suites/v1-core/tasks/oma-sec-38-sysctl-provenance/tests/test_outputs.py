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


def test_trace(tmp_path):
    def put(folder, name, content):
        p = tmp_path / folder / "sysctl.d" / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content)
        return p

    put("usr/lib", "30-base.conf", "a=1\nb=vendor\n")
    put("run", "30-base.conf", "a=2")
    put("etc", "30-base.conf", "# note\na = 4\n; b=comment\n")
    put("etc", "10-first.conf", "a=0\nc=low")
    put("usr/lib", "70-late.conf", "c = 6\n\nc=7")
    put("run", "80-site.conf", "a=bad").parent.mkdir(exist_ok=True)
    (tmp_path / "etc/sysctl.d/80-site.conf").symlink_to("/dev/null")
    for key, answer in [
        ("a", dict(value="4", source="etc/sysctl.d/30-base.conf", line=2)),
        ("b", None),
        ("c", dict(value="7", source="usr/lib/sysctl.d/70-late.conf", line=3)),
    ]:
        assert (
            json.loads(subprocess.check_output([ROOT / "bin/trace", tmp_path, key]))
            == answer
        )
