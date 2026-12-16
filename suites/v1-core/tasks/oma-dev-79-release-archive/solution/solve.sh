#!/usr/bin/env bash
set -euo pipefail
cd '/home/omarchy/src/release-archive'
cat > pack.py <<'FILE_EOF'
import gzip
import json
import os
from pathlib import Path
import sys
import tarfile


def pack(project, output):
    epoch = int(os.environ["SOURCE_DATE_EPOCH"])
    files = json.loads((project / "release.json").read_text())["files"]
    with (
        output.open("wb") as target,
        gzip.GzipFile(filename="", fileobj=target, mode="wb", mtime=epoch) as gz,
    ):
        with tarfile.open(fileobj=gz, mode="w") as archive:
            for name in sorted(set(files)):
                path = project / name
                stat = path.stat()
                info = tarfile.TarInfo(name)
                info.size = stat.st_size
                info.mtime = epoch
                info.mode = 0o755 if stat.st_mode & 0o111 else 0o644
                with path.open("rb") as stream:
                    archive.addfile(info, stream)


pack(Path(sys.argv[1]), Path(sys.argv[2]))
FILE_EOF

