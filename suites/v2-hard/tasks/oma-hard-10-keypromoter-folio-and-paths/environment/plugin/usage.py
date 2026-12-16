import hashlib
import json

def empty():
    return dict(counts={}, seen=[])

def valid(state):
    return (isinstance(state,dict) and isinstance(state.get("counts"),dict)
            and all(type(n) is int and n >= 0 for n in state["counts"].values())
            and isinstance(state.get("seen"),list)
            and all(isinstance(s,str) for s in state["seen"]))

def load(store):
    path = store.path / "usage.json"
    if not path.exists():
        return empty()
    raw = path.read_bytes()
    try:
        state = json.loads(raw)
        if not valid(state):
            raise ValueError("invalid usage database")
        return state
    except (ValueError,UnicodeError):
        return empty()

def save(store, state):
    store.write("usage.json",state)
