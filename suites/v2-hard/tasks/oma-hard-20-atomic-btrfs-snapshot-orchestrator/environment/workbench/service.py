from store import Document
from transfer import transfer
from retention import retain


def handle(request, state):
    op = request["op"]
    catalog = Document(state / "ledger.json")
    pending = Document(state / "pending.json")
    guard = Document(state / "coordinator.json")
    if guard.guard.exists() and guard.guard.stat().st_size:
        raise ValueError("stale coordinator")
    with guard.lock():
        ledger = catalog.read({"anchor": None, "received": {}})
        if op == "status":
            return ledger
        work = pending.read({})
        if op == "recover":
            if work:
                transfer(state, ledger, work, None)
        elif op == "send":
            transfer(state, ledger, request, request.get("fault"))
        elif work:
            raise ValueError("pending transfer")
        elif op == "anchor":
            if request["uuid"] not in ledger["received"]:
                raise ValueError("unknown anchor")
            ledger["anchor"] = request["uuid"]
            catalog.write(ledger)
        elif op == "prune":
            catalog.write(retain(ledger, request["keep"]))
        else:
            raise ValueError("unknown operation")
        return ledger
