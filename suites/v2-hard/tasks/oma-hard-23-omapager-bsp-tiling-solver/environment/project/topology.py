from layout import workspace
from scene import monitors, windows


def solve(scene):
    screens = monitors(scene["monitors"])
    primary = sorted(screens)[0]
    owners = {
        ws: (m if m in screens else primary) for ws, m in scene["workspaces"].items()
    }
    outer, inner = scene["outer"], scene["inner"]
    if any(type(n) is not int or n < 0 for n in (outer, inner)):
        raise ValueError("invalid gaps")
    groups = windows(scene["windows"], owners)
    placements = {}
    for ws, items in groups.items():
        if ws.startswith("special:"):
            continue
        placements.update(workspace(screens[owners[ws]], items, outer, inner))
    return dict(workspaces=owners, windows=placements)
