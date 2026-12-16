import json
from pathlib import Path
import subprocess

import pytest

ROOT = Path("/home/omarchy/src/dictation-actions")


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
            [
                {"type": "word", "text": "um"},
                {"type": "word", "text": "call"},
                {"type": "word", "text": "Tim"},
                {"type": "command", "text": "scratch"},
                {"type": "word", "text": "Kim"},
                {"type": "command", "text": "next"},
                {"type": "literal", "text": "um next"},
                {"type": "command", "text": "finish"},
                {"type": "word", "text": "skip"},
            ],
            {"items": ["call Kim", "um next"]},
        ),
        (
            [
                {"type": "command", "text": "scratch"},
                {"type": "command", "text": "next"},
                {"type": "word", "text": "umbrella"},
                {"type": "word", "text": "UH"},
                {"type": "literal", "text": "scratch"},
            ],
            {"items": ["umbrella scratch"]},
        ),
        (
            [
                {"type": "word", "text": "A"},
                {"type": "command", "text": "next"},
                {"type": "command", "text": "scratch"},
            ],
            {"items": ["A"]},
        ),
    ],
)
def test_examples(payload, expected):
    assert evaluate(payload) == expected
