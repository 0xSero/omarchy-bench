import json
from pathlib import Path
import subprocess

import pytest

ROOT = Path("/home/omarchy/src/gguf-shard-plan")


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


import struct


def header(count=5):
    return struct.pack("<4sIQQ", b"GGUF", 3, count, 10)


def inspect(folder):
    return subprocess.run(
        ["python3", ROOT / "inspect_set.py", folder, "mini.v[2]"],
        capture_output=True,
        text=True,
        timeout=5,
    )


def test_complete(tmp_path):
    stem = "mini.v[2]"
    for i, size in [(2, 0), (1, 21), (3, 9999999999)]:
        (tmp_path / f"{stem}-{i:05d}-of-00003.gguf").write_bytes(header(size) + b"xxx")
    for other in ["other-00001-of-00009.gguf", stem + "-00004-of-00003.gguf.part"]:
        (tmp_path / other).touch()
    p = inspect(tmp_path)
    assert p.returncode == 0, p.stderr
    assert json.loads(p.stdout) == {
        "entry": stem + "-00001-of-00003.gguf",
        "shards": 3,
        "tensors": 10000000020,
    }


@pytest.mark.parametrize(
    "files",
    [
        {},
        {"00001-of-00002": header()},
        {"00000-of-00001": header()},
        {"00001-of-00001": b"GGUF"},
        {"00001-of-00001": b"BAD!" + header()[4:]},
        {"00001-of-00001": b"GGUF" + bytes(20)},
        {"x": header()},
        {"00001-of-00001": header(), "00002-of-00002": header()},
    ],
)
def test_bad_sets(tmp_path, files):
    for suffix, data in files.items():
        (tmp_path / ("mini.v[2]-" + suffix + ".gguf")).write_bytes(data)
    p = inspect(tmp_path)
    assert (p.returncode, p.stdout) == (2, "")
