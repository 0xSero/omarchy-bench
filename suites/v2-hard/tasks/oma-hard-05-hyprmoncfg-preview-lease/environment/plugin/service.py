import uuid
from lease import arm, display, expire, now, switch
from layout import measure
from protocol import integer, text

def handle(store, request):
    op = request["op"]
    if op == "layout":
        return measure(integer(request,"available"), integer(request,"rows"))
    client = text(request,"client")
    with store.lock():
        lease = expire(store)
        owned = bool(lease)
        if op == "status":
            return dict(profile=display(store)["profile"], pending=bool(lease),
                        token=lease["token"] if owned else None)
        if op == "preview":
            ttl = integer(request,"ttl_ms",100)
            if ttl > 10000:
                raise ValueError("preview TTL exceeds limit")
            profile = text(request,"profile")
            lease = dict(client=client,token=uuid.uuid4().hex,prior=display(store)["profile"],
                         deadline=now()+ttl)
            arm(store, lease["token"], lease["deadline"])
            store.write("preview.json", lease)
            switch(store, profile)
            return lease["token"]
        if op not in ("keep","cancel"):
            raise ValueError("unknown preview action")
        if not owned:
            return False
        if op == "cancel":
            switch(store, lease["prior"])
        store.write("preview.json", None)
        return True
