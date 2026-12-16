import json, sys
from pathlib import Path
from raster import encode
from composition import render
from storage import publish
from dispatch import dispatch


def capture(req):
    w, h, rgb = render(req)
    fmt = req["format"]
    data = encode(w, h, rgb, fmt)
    path = publish(Path(req["directory"]), fmt, data)
    dispatch(path, data, fmt, req["clipboard"], req["notification"])
    return path


if __name__ == "__main__":
    print(capture(json.loads(Path(sys.argv[1]).read_text())))
