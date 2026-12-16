from contextlib import nullcontext
from boot import initial, publish
from process_table import provision
from protocol import integer

def handle(store, request):
    now = integer(request,"now")
    op = request["op"]
    with nullcontext():
        state = store.read("supervisor.json", initial())
        if op == "reload":
            if state["queued"] is None:
                state["queued"] = now
        elif op == "tick":
            queued = state["queued"]
            if queued is not None and now >= queued + 50:
                plugins = store.read("plugins.json", {})
                if any(type(delay) is not int or delay < 0 for delay in plugins.values()):
                    raise ValueError("invalid boot delay")
                generation = state["generation"] + 1
                provision(store, plugins, generation)
                state.update(generation=generation, start=now, queued=None, delays=plugins)
        else:
            raise ValueError("unknown supervisor request")
        store.write("supervisor.json", state)
        return publish(store,state,now)
