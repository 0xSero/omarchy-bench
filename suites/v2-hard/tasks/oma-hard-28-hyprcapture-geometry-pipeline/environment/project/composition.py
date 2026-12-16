from fractions import Fraction
from math import ceil, floor
from pathlib import Path
from raster import decode


def number(x):
    return Fraction(str(x))


def render(req):
    rx, ry, rw, rh = map(number, req["region"])
    scale = number(req["output_scale"])
    if min(rw, rh, scale) <= 0:
        raise ValueError("invalid region")
    width = ceil(rw * scale)
    height = ceil(rh * scale)
    pixels = bytearray(width * height * 3)
    for m in req["monitors"]:
        w, h, rgb = decode(Path(m["image"]).read_bytes())
        factor = number(m["scale"])
        for y in range(height):
            sy = floor((ry + (2 * y + 1) / (2 * scale) - number(m["y"])) * factor)
            if not 0 <= sy < h:
                continue
            for x in range(width):
                sx = floor((rx + x / scale - number(m["x"])) * factor)
                if 0 <= sx < w:
                    src = (sy * w + sx) * 3
                    dst = (y * width + x) * 3
                    pixels[dst : dst + 3] = rgb[src : src + 3]
    for ann in req["annotations"]:
        x, y, w, h = ann["rect"]
        color = bytes(ann["color"])
        if len(color) != 3:
            raise ValueError("invalid color")
        for v in range(max(y, 0), min(max(y, 0) + h, height)):
            for u in range(max(x, 0), min(x + w, width)):
                offset = 3 * (v * width + u)
                pixels[offset : offset + 3] = color
    return width, height, bytes(pixels)
