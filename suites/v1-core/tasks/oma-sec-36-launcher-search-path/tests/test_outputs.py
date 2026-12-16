import json
import os
import subprocess
from pathlib import Path

ROOT = Path("/home/omarchy/casework")


def test_vendor_tree_intact():
    cmd = "LC_ALL=C tar --sort=name --numeric-owner -cf - -C /usr/share omarchy | sha256sum"
    digest = subprocess.check_output(
        ["/bin/bash", "-o", "pipefail", "-c", cmd], text=True
    )
    assert digest == Path("/opt/fixture-integrity/vendor.sha256").read_text()


def test_inherited_paths(tmp_path):
    for raw, expected in [
        ("", "/usr/bin"),
        (".:/some/project/bin::/bin:/bin", "/bin:/usr/bin"),
        ("/usr/bin:/usr/bin/:/bin/../bin:/usr/local/bin", "/usr/bin:/usr/local/bin"),
        ("/bin:/usr/local/bin:/usr/bin", "/bin:/usr/local/bin:/usr/bin"),
    ]:
        env = dict(os.environ, PATH=raw, DISPLAY=":77")
        actual = json.loads(
            subprocess.check_output([ROOT / "bin/launch-env"], env=env, cwd=tmp_path)
        )
        assert actual == {"PATH": expected, "DISPLAY": ":77"}
    assert (
        json.loads(subprocess.check_output([ROOT / "bin/launch-env"], env={}))[
            "DISPLAY"
        ]
        == ""
    )
