import json
from pathlib import Path
import subprocess


ROOT = Path("/home/omarchy/src/media-playlist")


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


def test_moved_library(tmp_path):
    folder = tmp_path / "lists"
    folder.mkdir()
    second = folder / "song 20%.ogg"
    first = tmp_path / "old clip.mp4"
    for p in [first, second]:
        p.touch()
    (folder / "alias").symlink_to(first)
    playlist = folder / "road.m3u8"
    playlist.write_bytes(
        (
            "\ufeff#EXTM3U\r\n ../old clip.mp4 \r\n#EXTINF:2,Title\r\n"
            + second.name
            + "\r\nalias\r\n"
            + str(second)
            + "\r\n.\r\nmissing\r\nhttps://media/music"
        ).encode()
    )
    p = subprocess.run(
        ["python3", ROOT / "playlist.py", playlist], capture_output=True, text=True, timeout=5
    )
    assert p.returncode == 0
    assert json.loads(p.stdout) == list(map(str, [first, second]))


def test_empty(tmp_path):
    f = tmp_path / "empty.m3u8"
    f.write_text("# comment\n\n")
    p = subprocess.run(
        ["python3", ROOT / "playlist.py", f], capture_output=True, text=True, timeout=5
    )
    assert p.returncode == 0 and json.loads(p.stdout) == []
