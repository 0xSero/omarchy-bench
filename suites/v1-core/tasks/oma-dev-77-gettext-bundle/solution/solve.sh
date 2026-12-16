#!/usr/bin/env bash
set -euo pipefail
cd '/home/omarchy/src/gettext-bundle'
cat > compile.py <<'FILE_EOF'
import json
from pathlib import Path
import struct
import sys


def compile_mo(source):
    headers = (
        "Content-Type: text/plain; charset=UTF-8\n"
        f"Language: {source['language']}\nPlural-Forms: nplurals=2; plural=(n != 1);\n"
    )
    messages = {b"": headers.encode()}
    seen = set()
    for entry in source["entries"]:
        ident = (entry.get("context"), entry["id"])
        plural = "plural" in entry
        if ident in seen or len(entry["forms"]) != 1 + plural:
            raise ValueError("invalid or duplicate entry")
        seen.add(ident)
        key = entry["id"]
        if ident[0] is not None:
            key = ident[0] + "\x04" + key
        if plural:
            key += "\0" + entry["plural"]
        messages[key.encode()] = "\0".join(entry["forms"]).encode()
    keys = sorted(messages)
    size = len(keys)
    pool = bytearray()
    start = 28 + 16 * size

    def table(strings):
        index = bytearray()
        for value in strings:
            index.extend(struct.pack("<II", len(value), start + len(pool)))
            pool.extend(value + b"\0")
        return index

    originals = table(keys)
    translations = table(messages[k] for k in keys)
    return (
        struct.pack("<7I", 0x950412DE, 0, size, 28, 28 + 8 * size, 0, 0)
        + originals
        + translations
        + pool
    )


try:
    output = compile_mo(json.loads(Path(sys.argv[1]).read_text()))
    Path(sys.argv[2]).write_bytes(output)
except ValueError as error:
    print(error, file=sys.stderr)
    sys.exit(2)
FILE_EOF

