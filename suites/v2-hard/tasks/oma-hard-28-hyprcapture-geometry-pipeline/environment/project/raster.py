import struct, zlib, re
from pathlib import Path

SIG = b"\x89PNG\r\n\x1a\n"


def chunk(tag, data):
    return (
        struct.pack(">I", len(data))
        + tag
        + data
        + struct.pack(">I", zlib.crc32(tag + data))
    )


def encode(w, h, rgb, fmt):
    if fmt == "ppm":
        return f"P6\n{w} {h}\n255\n".encode() + rgb
    if fmt != "png":
        raise ValueError("unknown image format")
    rows = b"".join(b"\0" + rgb[y * w * 3 : (y + 1) * w * 3] for y in range(h))
    return (
        SIG
        + chunk(b"IHDR", struct.pack(">2I5B", w, h, 8, 2, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(rows))
        + chunk(b"IEND", b"")
    )


def paeth(a, b, c):
    p = a + b - c
    return min((a, b, c), key=lambda v: abs(p - v))


def decode(data):
    if data.startswith(b"P6"):
        header = re.match(
            rb"P6(?:\s+|#[^\n]*\n)+(\d+)(?:\s+|#[^\n]*\n)+(\d+)(?:\s+|#[^\n]*\n)+255(?:\r\n|\s)",
            data,
        )
        if not header:
            raise ValueError("unsupported PPM")
        w, h = map(int, header.groups())
        rgb = data[header.end() :]
    else:
        if not data.startswith(SIG):
            raise ValueError("invalid signature")
        i = len(SIG)
        packed = bytearray()
        w = h = 0
        while i < len(data):
            size = struct.unpack_from(">I", data, i)[0]
            tag = data[i + 4 : i + 8]
            body = data[i + 8 : i + 8 + size]
            crc = struct.unpack_from(">I", data, i + 8 + size)[0]
            if crc != zlib.crc32(tag + body):
                raise ValueError("bad checksum")
            i += size + 12
            if tag == b"IHDR":
                w, h, *flags = struct.unpack(">2I5B", body)
                if flags != [8, 2, 0, 0, 0]:
                    raise ValueError("unsupported PNG")
            elif tag == b"IDAT":
                packed.extend(body)
            elif tag == b"IEND":
                break
        rows = zlib.decompress(packed)
        stride = 3 * w
        if len(rows) != (stride + 1) * h:
            raise ValueError("invalid scanlines")
        prev = bytearray(stride)
        rgb = bytearray()
        for pos in range(0, len(rows), stride + 1):
            filt = rows[pos]
            row = bytearray(rows[pos + 1 : pos + stride + 1])
            for j in range(stride):
                a = row[j - 3] if j >= 3 else 0
                b = prev[j]
                c = prev[j - 3] if j >= 3 else 0
                offset = (0, a, b, (a + b) // 2, paeth(a, b, c))[filt]
                row[j] = (row[j] + offset) % 256
            rgb.extend(row)
            prev = row
    if min(w, h) < 1 or len(rgb) != w * h * 3:
        raise ValueError("invalid raster size")
    return w, h, bytes(rgb)
