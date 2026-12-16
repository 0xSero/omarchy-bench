from profiles import expand
from account import identity, window, fresh
from settings import currency
from store import Document


def handle(request, state):
    request = expand(request, state)
    index = identity(request)
    now, ttl = window(request)
    unit = currency(state, request)
    cache = Document(state / "cache.json")
    rows = cache.read({})
    with cache.lock():
        entry = rows.get(index)
        hit = fresh(entry, now, ttl)
        if not hit:
            value = request.get("reading")
            if type(value) is not int:
                raise ValueError("refresh unavailable")
            entry = {"value": value, "at": now}
            rows[index] = entry
            cache.write(rows)
    return {"reading": entry["value"], "hit": hit, "currency": unit}
