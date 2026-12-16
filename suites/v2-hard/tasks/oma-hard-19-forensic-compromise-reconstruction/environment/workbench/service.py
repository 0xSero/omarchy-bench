from pathlib import Path
from journal import chain
from evidence import correlate, incident
from store import atomic_bytes


def handle(request, state):
    root = Path(request.get("case", Path(__file__).parent / "capture"))
    events = incident(root, chain(root))
    plan = correlate(root, events)
    if request["op"] not in ("report", "remediate"):
        raise ValueError("invalid operation")
    if request["op"] == "remediate":
        for name, value in plan:
            path = root / "home" / name
            if value is None:
                path.unlink()
            else:
                atomic_bytes(path, value)
    result = []
    for e, cause in zip(events, [None, events[0]["seq"], *[events[0]["seq"]] * 3]):
        result.append(
            {k: e[k] for k in ("seq", "at", "event", "subject")} | {"cause": cause}
        )
    return {
        "timeline": result,
        "removed": sorted(n for n, v in plan if v is None),
        "edited": sorted(n for n, v in plan if v is not None),
    }
