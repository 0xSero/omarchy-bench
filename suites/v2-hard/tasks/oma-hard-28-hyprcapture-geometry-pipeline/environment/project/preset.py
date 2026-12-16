"""Build capture requests from saved desktop presets and user selections."""

import sys, json, argparse
from pathlib import Path
from fractions import Fraction
from raster import decode


def describe(m):
    path = Path(m["image"])
    w, h, _ = decode(path.read_bytes())
    scale = Fraction(str(m["scale"]))
    if scale <= 0:
        raise ValueError("invalid monitor scale")
    return Fraction(str(m["x"])), Fraction(str(m["y"])), w / scale, h / scale


def desktop(monitors):
    bounds = [describe(m) for m in monitors]
    if not bounds:
        raise ValueError("no screens")
    left = min(b[0] for b in bounds)
    top = min(b[1] for b in bounds)
    right = max(x + w for x, y, w, h in bounds)
    bottom = max(y + h for x, y, w, h in bounds)
    return left, top, right - left, bottom - top


def selection(p1, p2):
    x, y = map(Fraction, p1)
    a, b = map(Fraction, p2)
    if a == x or b == y:
        raise ValueError("selection has no area")
    return min(x, a), min(y, b), abs(a - x), abs(b - y)


def request(preset, region, annotations=()):
    required = (
        "monitors",
        "directory",
        "format",
        "output_scale",
        "notification",
        "clipboard",
    )
    if not all(name in preset for name in required):
        raise ValueError("incomplete preset")
    return {name: preset[name] for name in required} | dict(
        region=[str(n) for n in region], annotations=list(annotations)
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("preset", type=Path)
    select = parser.add_mutually_exclusive_group(required=True)
    select.add_argument("--desktop", action="store_true")
    select.add_argument("--monitor", type=int)
    select.add_argument("--select", nargs=4, metavar=("X1", "Y1", "X2", "Y2"))
    parser.add_argument("--annotations", type=Path)
    args = parser.parse_args()
    cfg = json.loads(args.preset.read_text())
    if args.select:
        region = selection(args.select[:2], args.select[2:])
    elif args.monitor is not None:
        region = describe(cfg["monitors"][args.monitor])
    else:
        region = desktop(cfg["monitors"])
    notes = json.loads(args.annotations.read_text()) if args.annotations else []
    print(json.dumps(request(cfg, region, notes), ensure_ascii=False))


if __name__ == "__main__":
    main()
