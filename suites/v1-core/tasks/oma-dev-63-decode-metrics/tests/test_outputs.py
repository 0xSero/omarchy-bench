import json
from pathlib import Path
import subprocess

import pytest

ROOT = Path("/home/omarchy/src/decode-metrics")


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
                {
                    "model": "x",
                    "status": "ok",
                    "start_ms": 0,
                    "first_ms": 100,
                    "end_ms": 1100,
                    "tokens": 11,
                },
                {
                    "model": "x",
                    "status": "ok",
                    "start_ms": 30,
                    "first_ms": 40,
                    "end_ms": 3040,
                    "tokens": 7,
                },
                {
                    "model": "y",
                    "status": "ok",
                    "start_ms": 10,
                    "first_ms": 10,
                    "end_ms": 310,
                    "tokens": 2,
                },
            ],
            {
                "x": {"runs": 2, "ttft_ms": 55, "decode_tps": 4},
                "y": {"runs": 1, "ttft_ms": 0, "decode_tps": 3.333},
            },
        ),
        (
            [
                {"model": "x", "status": "error"},
                {
                    "model": "x",
                    "status": "ok",
                    "start_ms": 2,
                    "first_ms": 1,
                    "end_ms": 10,
                    "tokens": 5,
                },
                {
                    "model": "x",
                    "status": "ok",
                    "start_ms": 1,
                    "first_ms": 5,
                    "end_ms": 5,
                    "tokens": 2,
                },
                {
                    "model": "x",
                    "status": "ok",
                    "start_ms": 0,
                    "first_ms": 1,
                    "end_ms": 5,
                    "tokens": 1,
                },
            ],
            {},
        ),
    ],
)
def test_examples(payload, expected):
    assert evaluate(payload) == expected
