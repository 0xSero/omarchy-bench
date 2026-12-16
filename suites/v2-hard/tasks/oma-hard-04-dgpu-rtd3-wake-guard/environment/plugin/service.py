from contextlib import nullcontext
from pci import enumerate_cards
from protocol import integer
from telemetry import observe

def handle(store, request):
    if request["op"] != "poll":
        raise ValueError("unrecognized telemetry action")
    now = integer(request, "now")
    with nullcontext():
        history = store.read("gpu-cache.json", {})
        result = {}
        for node, status in enumerate_cards(store.path):
            row = history.setdefault("gpu", {})
            result[node.name] = observe(store.path, node, status, now, row)
        store.write("gpu-cache.json", history)
        return result
