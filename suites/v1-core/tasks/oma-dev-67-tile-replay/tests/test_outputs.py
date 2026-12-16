import json
from pathlib import Path
import subprocess

import pytest

ROOT = Path("/home/omarchy/src/tile-replay")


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
        (
            {
                "board": [[2, 2, 2, 2], [0, 2, 0, 2], [4, 2, 2, 0], [0, 0, 0, 0]],
                "direction": "left",
            },
            {
                "board": [[4, 4, 0, 0], [4, 0, 0, 0], [4, 4, 0, 0], [0, 0, 0, 0]],
                "score": 16,
                "moved": True,
            },
        ),
        (
            {"board": [[2, 4], [2, 4]], "direction": "down"},
            {"board": [[0, 0], [4, 8]], "score": 12, "moved": True},
        ),
        (
            {"board": [[2, 4], [4, 2]], "direction": "up"},
            {"board": [[2, 4], [4, 2]], "score": 0, "moved": False},
        ),
        (
            {"board": [[2, 2, 2], [0, 0, 0], [0, 0, 0]], "direction": "right"},
            {"board": [[0, 2, 4], [0, 0, 0], [0, 0, 0]], "score": 4, "moved": True},
        ),
    ],
)
def test_examples(payload, expected):
    assert evaluate(payload) == expected
