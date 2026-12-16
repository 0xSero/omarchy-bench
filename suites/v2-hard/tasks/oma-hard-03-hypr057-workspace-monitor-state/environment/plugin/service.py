from feed import append, replay

def handle(store, request):
    op = request["op"]
    if op not in ("view","apply"):
        raise ValueError("unknown station action")
    with store.lock():
        if op == "view":
            return store.read("view.json", replay({}))
        feed = store.read("events.json", {})
        append(feed, request["events"])
        view = replay(feed)
        store.write("events.json", feed)
        store.write("view.json", view)
        return view
