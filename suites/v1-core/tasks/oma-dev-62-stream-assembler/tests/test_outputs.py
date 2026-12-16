import json
from pathlib import Path
import subprocess

import pytest

ROOT = Path("/home/omarchy/src/stream-assembler")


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


def collect(text):
    return subprocess.run(
        ["python3", ROOT / "collect.py"], input=text, capture_output=True, text=True, timeout=5
    )


def test_interleaved_calls():
    def chunk(delta):
        return "data: " + json.dumps(
            {
                "choices": [
                    {"index": 1, "delta": {"content": "skip"}},
                    {"index": 0, "delta": delta},
                ]
            }
        )

    a = {"index": 8, "id": "second", "function": {"name": "op", "arguments": "{"}}
    b = {"index": 2, "id": "first", "function": {"name": "say", "arguments": "[]"}}
    tail = {"index": 8, "function": {"name": "en", "arguments": "}"}}
    lines = [
        ": heartbeat",
        "event: message",
        chunk({"content": "左", "tool_calls": [a, b]}),
        "",
        'data: {"choices":[]}',
        chunk({"content": "右", "tool_calls": [tail]}),
        "data:[DONE]",
        "data: junk",
    ]
    proc = collect("\r\n".join(lines))
    assert proc.returncode == 0, proc.stderr
    assert json.loads(proc.stdout) == {
        "content": "左右",
        "tools": [
            {"id": "first", "name": "say", "arguments": "[]"},
            {"id": "second", "name": "open", "arguments": "{}"},
        ],
    }


@pytest.mark.parametrize("stream", ["", "data: nope\ndata: [DONE]", 'data: {"choices":[]}'])
def test_incomplete_stream(stream):
    p = collect(stream)
    assert (p.returncode, p.stdout) == (2, "")


def test_empty_stream():
    result = collect("data: [DONE]\n")
    assert result.returncode == 0
    assert json.loads(result.stdout) == {"content": "", "tools": []}
