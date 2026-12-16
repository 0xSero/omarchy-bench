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
        cursor = end if length else end + 1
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
