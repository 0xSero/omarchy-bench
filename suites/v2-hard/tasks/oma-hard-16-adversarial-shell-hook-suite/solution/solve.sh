#!/usr/bin/env bash
set -euo pipefail
cd /home/omarchy/workbench
cat > 'event.py' <<'ORACLE_MODULE'
"""Offline desktop event recorder. It never dispatches system commands."""

import json
import os
import sys
import tempfile
from pathlib import Path


def emit(action, values):
    print(json.dumps({"action": action, "argv": values}, ensure_ascii=False))


def preview(directory, value):
    descriptor, name = tempfile.mkstemp(prefix="preview-", dir=directory)
    try:
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(value.encode())
            stream.flush()
            os.fsync(stream.fileno())
    except BaseException:
        Path(name).unlink(missing_ok=True)
        raise
    emit("preview", [name])


if __name__ == "__main__":
    action, *values = sys.argv[1:]
    if action == "preview":
        preview(*values)
    else:
        emit(action, values)
ORACLE_MODULE
cat > 'media-hook' <<'ORACLE_MODULE'
#!/usr/bin/env bash
set -euo pipefail
here=$(dirname -- "$0")
state=$1
shift
(( $# >= 1 ))
exec python "$here/event.py" media -- "$@"
ORACLE_MODULE
cat > 'usb-mount-hook' <<'ORACLE_MODULE'
#!/usr/bin/env bash
set -euo pipefail
here=$(dirname -- "$0")
state=$1
shift
(( $# >= 1 ))
exec python "$here/event.py" mount -- "$@"
ORACLE_MODULE
cat > 'toast-markup' <<'ORACLE_MODULE'
#!/usr/bin/env bash
set -euo pipefail
here=$(dirname -- "$0")
state=$1
shift
(( $# == 1 ))
s=$1
s=${s//&/\&amp;}
s=${s//</\&lt;}
s=${s//>/\&gt;}
s=${s//\"/\&quot;}
s=${s//\'/\&apos;}
exec python "$here/event.py" toast "$s"
ORACLE_MODULE
cat > 'url-dispatch' <<'ORACLE_MODULE'
#!/usr/bin/env bash
set -euo pipefail
here=$(dirname -- "$0")
state=$1
shift
(( $# == 1 ))
case "$1" in
    *[$'\r\n\t\v\f ']* ) exit 2 ;;
    https://?*|http://?*) ;;
    *) exit 2 ;;
esac
exec python "$here/event.py" open -- "$1"
ORACLE_MODULE
cat > 'capture.py' <<'ORACLE_MODULE'
"""Decode frames emitted by the desktop clipboard and mount collectors."""

import base64
import binascii
import struct


def unsigned(raw, cursor, size):
    end = cursor + size
    if end > len(raw):
        raise ValueError("truncated event header")
    return int.from_bytes(raw[cursor:end], "big"), end


def arguments(raw):
    if not raw.startswith(b"OHK1"):
        raise ValueError("unknown event version")
    count, cursor = unsigned(raw, 4, 2)
    if count > 256:
        raise ValueError("too many event fields")
    fields = []
    for _ in range(count):
        length, cursor = unsigned(raw, cursor, 4)
        end = cursor + length
        if end > len(raw):
            raise ValueError("truncated event value")
        field = raw[cursor:end].decode("utf-8")
        if "\0" in field:
            raise ValueError("NUL in event field")
        fields.append(field)
        cursor = end
    if cursor != len(raw):
        raise ValueError("trailing bytes in event")
    return fields


def expand(request, state):
    if "frame" not in request:
        return request
    if "values" in request:
        raise ValueError("ambiguous event input")
    try:
        raw = base64.b64decode(request["frame"], validate=True)
    except binascii.Error as exc:
        raise ValueError("invalid event encoding") from exc
    return dict(request, values=arguments(raw))
ORACLE_MODULE
