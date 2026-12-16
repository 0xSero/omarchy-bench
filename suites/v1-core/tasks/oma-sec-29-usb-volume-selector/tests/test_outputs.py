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


def test_device_identity(tmp_path):
    def row(uuid, mount, removable=True):
        return dict(
            uuid=uuid, mount=mount, removable=removable, label="two $() ; [volumes]"
        )

    rows = [
        row("1111", "/media/-a ; $()"),
        row("2222", "/media/b"),
        row("3333", None),
        row("4444", "/system", False),
        row("5555", "/mnt/x"),
        row("5555", None),
    ]
    f = tmp_path / "devices.json"
    f.write_text(json.dumps(rows))
    for uuid in ["1111", "2222", "3333", "4444", "5555", "6666"]:
        p = subprocess.run(
            [ROOT / "bin/select-volume", f, uuid], capture_output=True, text=True
        )
        if uuid in {"1111", "2222"}:
            assert (
                p.returncode == 0
                and p.stdout
                == next(r["mount"] for r in rows if r["uuid"] == uuid) + "\n"
            )
        else:
            assert p.returncode != 0 and p.stdout == ""
