import json
from pathlib import Path
import subprocess

import pytest

ROOT = Path("/home/omarchy/src/picker-backport")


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


def git(*args):
    return subprocess.check_output(
        ["git", "-c", "safe.directory=" + str(ROOT), "-C", ROOT, *args], text=True
    ).strip()


def test_history():
    assert git("branch", "--show-current") == "release"
    base = git("rev-parse", "release-base")
    assert git("rev-list", "--parents", "-1", "HEAD").split()[1:] == [base]
    source = git("rev-parse", "upstream-json")
    assert [base, source] == Path("/var/lib/oma-bench/picker-refs").read_text().splitlines()
    assert f"(cherry picked from commit {source})" in git("log", "-1", "--format=%B")
    assert git("log", "-1", "--format=%s", "upstream-json") == "Support structured picker export"
    assert (
        git("log", "-1", "--format=%s", "release-base")
        == "Hide dot entries and keep casefolded display order"
    )
    assert git("status", "--porcelain") == ""


@pytest.mark.parametrize(
    "names", [["z", "a", "A", ".private", "Résumé file", "b"], [], [".", "..", ".env"]]
)
def test_export(names):
    import os

    result = subprocess.run(
        ["python3", ROOT / "export.py", *names],
        env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
        capture_output=True,
        text=True,
        timeout=5,
    )
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout) == [
        {"name": n} for n in sorted(names, key=str.casefold) if not n.startswith(".")
    ]
