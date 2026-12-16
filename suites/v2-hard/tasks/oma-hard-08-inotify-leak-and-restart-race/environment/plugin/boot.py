def initial():
    return dict(generation=0, queued=None, start=None, delays={})

def present(state, now):
    if state["queued"] is not None:
        return "queued", []
    if state["start"] is None:
        return "idle", []
    ready = [name for name,delay in state["delays"].items()
             if now >= state["start"] + delay]
    phase = "ready" if ready or not state["delays"] else "booting"
    return phase, ready

def publish(store, state, now):
    phase, ready = present(state,now)
    lock = store.path / "ready.lock"
    if phase == "ready" and not lock.exists():
        store.write_bytes("ready.lock", str(state["generation"]).encode())
    return dict(phase=phase, generation=state["generation"], ready=ready)
