from contextlib import nullcontext
from protocol import text
from hints import match
from usage import load, save

def handle(store, request):
    op = request["op"]
    if op not in ("hint","stats","record"):
        raise ValueError("unknown promoter action")
    with nullcontext():
        if op == "stats":
            return load(store)["counts"]
        bindings = store.read("bindings.json", [])
        home = store.read("session.json", {})["home"]
        result = match(bindings, request["argv"], home)
        if op == "record":
            event = text(request,"event")
            state = load(store)
            for name in result["matches"]:
                state["counts"][name] = state["counts"].get(name,0)+1
            state["seen"].append(event)
            save(store,state)
        return result
