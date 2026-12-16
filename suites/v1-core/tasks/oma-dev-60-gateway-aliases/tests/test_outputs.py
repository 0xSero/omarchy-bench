import json
from pathlib import Path
import subprocess

import pytest

ROOT = Path("/home/omarchy/src/gateway-aliases")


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
                "models": {"m": "http://localhost:9000/v1"},
                "aliases": {"chat": "fast", "fast": "m", "bad": "bad"},
                "request": "chat",
            },
            {"model": "m", "backend": "http://localhost:9000/v1"},
        ),
        (
            {"models": {"m": "local"}, "aliases": {"m": "missing"}, "request": "m"},
            {"model": "m", "backend": "local"},
        ),
    ],
)
def test_examples(payload, expected):
    assert evaluate(payload) == expected


@pytest.mark.parametrize(
    "payload",
    [
        {"models": {}, "aliases": {"a": "b", "b": "a"}, "request": "a"},
        {"models": {}, "aliases": {"a": "z"}, "request": "a"},
    ],
)
def test_invalid_input(payload):
    result = invoke(payload)
    assert result.returncode == 2
    assert result.stdout == ""
