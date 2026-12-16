import json
from pathlib import Path
import subprocess

import pytest

ROOT = Path("/home/omarchy/src/tetromino-lock")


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
                "board": ["#...", "....", "##..", "##.."],
                "cells": [[2, 2], [3, 2], [2, 3], [3, 3]],
            },
            {"board": ["....", "....", "#...", "...."], "cleared": 2, "status": "locked"},
        ),
        (
            {"board": ["....", ".#..", "...."], "cells": [[0, 0], [0, 1], [1, 0], [1, 1]]},
            {"board": ["....", ".#..", "...."], "cleared": 0, "status": "blocked"},
        ),
        (
            {"board": ["....", "...."], "cells": [[-1, 0], [0, 0], [0, 1], [0, 2]]},
            {"board": ["....", "...."], "cleared": 0, "status": "blocked"},
        ),
        (
            {"board": ["....", "...."], "cells": [[0, 0], [1, 0], [1, 1], [1, 2]]},
            {"board": ["#...", "###."], "cleared": 0, "status": "locked"},
        ),
    ],
)
def test_examples(payload, expected):
    assert evaluate(payload) == expected
