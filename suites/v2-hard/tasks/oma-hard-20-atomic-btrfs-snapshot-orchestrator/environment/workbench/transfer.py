from store import Document, sync_directory
from volumes import validate


def transfer(state, ledger, intent, fault):
    pending = Document(state / "pending.json")
    catalog = Document(state / "ledger.json")
    uuid = intent["uuid"]
    parent = intent["parent"]
    record = validate(state, ledger, uuid, parent)
    existing = pending.read({})
    if existing and (existing["uuid"], existing["parent"]) != (uuid, parent):
        raise ValueError("stream already in progress")
    if uuid in ledger["received"]:
        return
    if not existing:
        pending.write({"uuid": uuid, "parent": parent, "phase": "prepared"})
        if fault == "after-prepare":
            raise ValueError("interrupted send")
    if pending.read({})["phase"] == "prepared":
        pending.write({"uuid": uuid, "parent": parent, "phase": "received"})
        if fault == "after-receive":
            ledger["received"][uuid] = record
            catalog.write(ledger)
            raise ValueError("interrupted receive")
    ledger["received"][uuid] = record
    catalog.write(ledger)
    if fault == "after-publish":
        raise ValueError("interrupted acknowledgment")
    pending.path.unlink()
    sync_directory(state)
