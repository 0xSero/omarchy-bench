import json
from pathlib import Path
import subprocess


ROOT = Path("/home/omarchy/src/notebook-links")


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


def test_nested_notebook(tmp_path):
    root = tmp_path / "vault"
    folder = root / "nested"
    folder.mkdir(parents=True)
    (root / "OK space.txt").touch()
    (tmp_path / "outside").touch()
    (root / "a.md").write_text("[dead](A) [lost](B) ![i](ignore)\n")
    (folder / "book.md").write_text(
        "[ok](../OK%20space.txt?x#title) [web](mailto:me)\n"
        "```lang\n[skip](none)\n```\n[up](../../outside) [dir](../nested) [abs](/a) [self](#a)\n"
    )
    proc = subprocess.run(
        ["python3", ROOT / "audit.py", root], capture_output=True, text=True, timeout=5
    )
    assert proc.returncode == 0
    assert json.loads(proc.stdout) == [
        {"source": "a.md", "line": 1, "target": "A"},
        {"source": "a.md", "line": 1, "target": "B"},
        {"source": "nested/book.md", "line": 5, "target": "../../outside"},
        {"source": "nested/book.md", "line": 5, "target": "../nested"},
    ]


def test_empty(tmp_path):
    p = subprocess.run(
        ["python3", ROOT / "audit.py", tmp_path], capture_output=True, text=True, timeout=5
    )
    assert p.returncode == 0 and json.loads(p.stdout) == []
