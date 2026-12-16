import json
from pathlib import Path
import subprocess


ROOT = Path("/home/omarchy/src/hex-captions")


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


def render(rows):
    p = subprocess.run(
        ["python3", ROOT / "captions.py"],
        input=json.dumps(rows),
        text=True,
        capture_output=True,
        timeout=5,
    )
    assert p.returncode == 0
    return p.stdout


def test_cues():
    rows = [
        (700, 800, "buried"),
        (3599999, 3600010, " hour"),
        (-9, 1000, "first"),
        (-15, 1200, "  follow\nup  "),
        (950, 1500, "À"),
        (1300, 3600000, "  "),
    ]
    assert render([dict(start_ms=a, end_ms=b, text=t) for a, b, t in rows]) == (
        "1\n00:00:00,000 --> 00:00:01,000\nfirst\n\n"
        "2\n00:00:01,000 --> 00:00:01,200\nfollow up\n\n"
        "3\n00:00:01,200 --> 00:00:01,500\nÀ\n\n"
        "4\n00:59:59,999 --> 01:00:00,010\nhour\n"
    )


def test_empty():
    assert render([]) == ""
    assert render([{"start_ms": 1, "end_ms": 1, "text": "skip"}]) == ""
