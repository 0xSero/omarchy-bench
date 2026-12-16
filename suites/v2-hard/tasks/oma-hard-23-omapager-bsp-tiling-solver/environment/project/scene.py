from dataclasses import dataclass
from fractions import Fraction
from geometry import Rect


@dataclass
class Window:
    id: str
    workspace: str
    mode: str
    rect: Rect | None

    @classmethod
    def read(cls, raw):
        mode = raw.get("mode", "tile")
        if mode not in ("tile", "fullscreen", "float", "pinned"):
            raise ValueError("unknown mode")
        box = Rect(*raw["rect"]) if mode in ("float", "pinned") else None
        return cls(raw["id"], raw["workspace"], mode, box)


def monitors(entries):
    result = {}
    for m in entries:
        name = m["name"]
        scale = Fraction(str(m["scale"]))
        if name in result or scale <= 0:
            raise ValueError("invalid monitor")
        result[name] = Rect(
            m["x"], m["y"], round(m["width"] / scale), round(m["height"] / scale)
        )
    if not result:
        raise ValueError("no live monitors")
    return result


def windows(entries, assignments):
    result = {group: [] for group in assignments}
    seen = set()
    for entry in entries:
        win = Window.read(entry)
        if win.id in seen or win.workspace not in assignments:
            raise ValueError("invalid window")
        seen.add(win.id)
        result[win.workspace].append(win)
    return result
