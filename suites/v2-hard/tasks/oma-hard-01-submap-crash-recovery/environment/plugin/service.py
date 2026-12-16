import os
import time
import uuid
from protocol import text
from capture import dispatch, stamp, release, monitor

def handle(store, request):
    op = request["op"]
    if op == "status":
        return store.read("lease.json", None)
    label = text(request, "session")
    with store.lock():
        lease = store.read("lease.json", None)
        if op == "close":
            if lease is None:
                return False
            release(store, lease)
            return True
        if op != "toggle":
            raise ValueError("unknown capture action")
        lease = dict(session=label, pid=os.getpid(), birth=stamp(os.getpid()), token=uuid.uuid4().hex)
        store.write("lease.json", lease)
        monitor(store, lease)
        dispatch(store, "submap", "cast")
        dispatch(store, "modifier", "+SUPER")
    while store.read("lease.json", None) == lease:
        time.sleep(0.02)
    return True
