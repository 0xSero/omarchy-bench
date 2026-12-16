#!/usr/bin/env bash
set -euo pipefail
cd /home/omarchy/workbench
cat > 'volumes.py' <<'ORACLE_MODULE'
from store import Document


def validate(state, ledger, uuid, parent):
    if not isinstance(uuid, str) or not uuid:
        raise ValueError("invalid sender")
    if parent is not None and (not isinstance(parent, str) or not parent):
        raise ValueError("invalid parent")
    src = Document(state / "source.json").read({})[uuid]
    if src["readonly"] is not True or src["parent"] != parent:
        raise ValueError("invalid source")
    if parent is not None:
        previous = ledger["received"].get(parent)
        if previous is None or previous["receivedUuid"] != parent:
            raise ValueError("receiver parent identity mismatch")
    entry = {"receivedUuid": uuid, "parent": parent, "sequence": src["sequence"]}
    if uuid in ledger["received"] and ledger["received"][uuid] != entry:
        raise ValueError("conflicting received volume")
    return entry
ORACLE_MODULE
cat > 'retention.py' <<'ORACLE_MODULE'
def retain(ledger, count):
    if type(count) is not int or count < 0:
        raise ValueError("invalid retention limit")
    rows = ledger["received"]
    ordered = sorted(rows, key=lambda u: (rows[u]["sequence"], u), reverse=True)
    protect = set(ordered[:count])
    if ledger["anchor"] is not None:
        protect.add(ledger["anchor"])
    frontier = list(protect)
    while frontier:
        parent = rows[frontier.pop()]["parent"]
        if parent is not None and parent not in protect:
            protect.add(parent)
            frontier.append(parent)
    ledger["received"] = {u: r for u, r in rows.items() if u in protect}
    return ledger
ORACLE_MODULE
cat > 'transfer.py' <<'ORACLE_MODULE'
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
    if not existing and uuid in ledger["received"]:
        return
    if not existing:
        pending.write({"uuid": uuid, "parent": parent, "phase": "prepared"})
        if fault == "after-prepare":
            raise ValueError("interrupted send")
    if pending.read({})["phase"] == "prepared":
        pending.write({"uuid": uuid, "parent": parent, "phase": "received"})
        if fault == "after-receive":
            raise ValueError("interrupted receive")
    ledger["received"][uuid] = record
    catalog.write(ledger)
    if fault == "after-publish":
        raise ValueError("interrupted acknowledgment")
    pending.path.unlink()
    sync_directory(state)
ORACLE_MODULE
cat > 'service.py' <<'ORACLE_MODULE'
from store import Document
from transfer import transfer
from retention import retain


def handle(request, state):
    op = request["op"]
    catalog = Document(state / "ledger.json")
    pending = Document(state / "pending.json")
    guard = Document(state / "coordinator.json")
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
ORACLE_MODULE
