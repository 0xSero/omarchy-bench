from pathlib import Path
import subprocess

import pytest

ROOT = Path("/home/omarchy/src/plain-range-edit")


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


@pytest.mark.parametrize(
    "raw,a,b,text,expected",
    [
        ("\ufeffÅ😀\r\n終\r\n", 1, 3, "x\ny", "\ufeffÅx\r\ny終\r\n"),
        ("zero\nline", 4, 5, "", "zeroline"),
        ("", 0, 0, "a\nb", "a\nb"),
        ("abc", 3, 3, "!", "abc!"),
    ],
)
def test_edit(tmp_path, raw, a, b, text, expected):
    f = tmp_path / "draft"
    f.write_bytes(raw.encode())
    p = subprocess.run(["python3", ROOT / "replace.py", f, str(a), str(b), text], timeout=5)
    assert p.returncode == 0
    assert f.read_bytes() == expected.encode()


@pytest.mark.parametrize("a,b", [("-1", "1"), ("1", "0"), ("0", "4"), ("one", "1")])
def test_bad_range(tmp_path, a, b):
    f = tmp_path / "draft"
    f.write_bytes(b"abc")
    p = subprocess.run(["python3", ROOT / "replace.py", f, a, b, "X"], timeout=5)
    assert p.returncode == 2 and f.read_bytes() == b"abc"
