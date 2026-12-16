#!/usr/bin/env bash
set -euo pipefail
cd '/home/omarchy/src/plain-range-edit'
cat > replace.py <<'FILE_EOF'
import codecs
from pathlib import Path
import sys


def replace(path, start, end, insertion):
    raw = path.read_bytes()
    prefix = codecs.BOM_UTF8 if raw.startswith(codecs.BOM_UTF8) else b""
    text = raw[len(prefix) :].decode()
    newline = "\r\n" if "\r\n" in text else "\n"
    text = text.replace("\r\n", "\n")
    a, b = int(start), int(end)
    if not 0 <= a <= b <= len(text):
        raise ValueError("outside selection")
    edited = text[:a] + insertion + text[b:]
    path.write_bytes(prefix + edited.replace("\n", newline).encode())


try:
    replace(Path(sys.argv[1]), *sys.argv[2:])
except ValueError:
    sys.exit(2)
FILE_EOF

