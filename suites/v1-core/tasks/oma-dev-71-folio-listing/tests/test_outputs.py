import json
from pathlib import Path
import subprocess

import pytest

ROOT = Path("/home/omarchy/src/folio-listing")


def test_system_tree_integrity():
    actual = subprocess.check_output(
        [
            "bash",
            "-o",
            "pipefail",
            "-c",
            "tar --sort=name --format=gnu --numeric-owner --mtime=@0 -cf - -C /usr/share omarchy | sha256sum",
        ],
        text=True,
    )
    assert actual == Path("/var/lib/oma-bench/share.sha256").read_text()


@pytest.mark.parametrize("show", [True, False])
def test_picker(tmp_path, show):
    for name in ["img11", "Img2", "img02", "IMG2", ".cache"]:
        (tmp_path / name).touch()
    for name in ["z10", "z2"]:
        (tmp_path / name).mkdir()
    (tmp_path / "a").symlink_to(tmp_path / "z10")
    (tmp_path / "b").symlink_to(tmp_path / "missing")
    proc = subprocess.run(
        ["python3", ROOT / "listing.py", tmp_path, *(["--all"] if show else [])],
        capture_output=True,
        text=True,
        timeout=5,
    )
    assert proc.returncode == 0
    assert json.loads(proc.stdout) == ["z2", "z10"] + ([".cache"] if show else []) + [
        "a",
        "b",
        "IMG2",
        "Img2",
        "img02",
        "img11",
    ]
