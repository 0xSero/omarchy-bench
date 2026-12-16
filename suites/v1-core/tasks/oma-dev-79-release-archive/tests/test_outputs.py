import json
from pathlib import Path
import subprocess


ROOT = Path("/home/omarchy/src/release-archive")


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


import os
import struct
import tarfile


def test_reproducibility(tmp_path):
    project = tmp_path / "src"
    (project / "bin").mkdir(parents=True)
    data = {"bin/hé lper": b"#!/bin/sh\n", "Main.qml": b"import QtQuick\n"}
    for name, value in data.items():
        (project / name).write_bytes(value)
    (project / "bin/hé lper").chmod(0o711)
    (project / "Main.qml").chmod(0o600)
    (project / "scratch.log").touch()
    outputs = []
    for i, sequence in enumerate([list(data) * 2, sorted(data)]):
        (project / "release.json").write_text(json.dumps({"files": sequence}))
        os.utime(project / "Main.qml", (99, 100 + 50 * i))
        output = tmp_path / f"release-{i}.tgz"
        subprocess.run(
            ["python3", ROOT / "pack.py", project, output],
            env={**os.environ, "SOURCE_DATE_EPOCH": "1670000999"},
            check=True,
            timeout=5,
        )
        outputs.append(output.read_bytes())
        assert struct.unpack_from("<I", outputs[-1], 4)[0] == 1670000999
        assert not outputs[-1][3] & 8
        with tarfile.open(output) as archive:
            assert archive.getnames() == sorted(data)
            for info in archive:
                assert info.isfile() and archive.extractfile(info).read() == data[info.name]
                assert (info.uid, info.gid, info.uname, info.gname, info.mtime) == (
                    0,
                    0,
                    "",
                    "",
                    1670000999,
                )
                assert info.mode == (0o755 if info.name.startswith("bin/") else 0o644)
    assert outputs[0] == outputs[1]
