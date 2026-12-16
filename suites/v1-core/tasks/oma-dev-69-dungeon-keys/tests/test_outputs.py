import json
from pathlib import Path
import subprocess

import pytest

ROOT = Path("/home/omarchy/src/dungeon-keys")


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


def invoke(payload, *args):
    return subprocess.run(
        ["python3", ROOT / "tool.py", *args],
        input=json.dumps(payload),
        text=True,
        capture_output=True,
        timeout=5,
    )


def evaluate(payload):
    proc = invoke(payload)
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout)


@pytest.mark.parametrize(
    ("payload", "expected"),
    [
        (["a.SAE"], "LLRRRR"),
        (["S..", "...", "..E"], "DDRR"),
        (["SF.E"], None),
        (["E#S", "..."], "DLLU"),
        (["S.E"], "RR"),
    ],
)
def test_examples(payload, expected):
    assert evaluate(payload) == expected
