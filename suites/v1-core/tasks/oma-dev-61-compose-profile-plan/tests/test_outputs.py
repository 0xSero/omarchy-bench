import json
from pathlib import Path
import subprocess

import pytest

ROOT = Path("/home/omarchy/src/compose-profile-plan")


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
                "profiles": ["gpu"],
                "services": {
                    "z": {},
                    "b": {},
                    "a": {"profiles": ["gpu", "test"], "depends_on": ["b"]},
                    "x": {"profiles": ["cpu"], "depends_on": ["missing"]},
                },
            },
            ["b", "a", "z"],
        ),
        (
            {
                "profiles": [],
                "services": {"web": {"depends_on": ["db", "cache"]}, "db": {}, "cache": {}},
            },
            ["cache", "db", "web"],
        ),
        ({"profiles": [], "services": {"a": {"profiles": ["x"]}}}, []),
        (
            {
                "profiles": [],
                "services": {
                    "inference": {
                        "ports": [{"target": 8000, "published": 8000, "host_ip": "::1"}]
                    },
                    "lab": {"profiles": ["debug"], "ports": ["8000:8000"]},
                },
            },
            ["inference"],
        ),
    ],
)
def test_examples(payload, expected):
    assert evaluate(payload) == expected


@pytest.mark.parametrize(
    "payload",
    [
        {"profiles": [], "services": {"a": {"depends_on": ["b"]}, "b": {"profiles": ["gpu"]}}},
        {"profiles": [], "services": {"a": {"depends_on": ["a"]}}},
        {"profiles": [], "services": {"a": {"depends_on": ["typo"]}}},
        {"profiles": [], "services": {"engine": {"ports": [{"target": 8000}]}}},
        {"profiles": [], "services": {"engine": {"ports": ["8000:8000"]}}},
        {
            "profiles": [],
            "services": {"engine": {"ports": [{"host_ip": "0.0.0.0", "target": 8000}]}},
        },
    ],
)
def test_invalid_input(payload):
    result = invoke(payload)
    assert result.returncode == 2
    assert result.stdout == ""
