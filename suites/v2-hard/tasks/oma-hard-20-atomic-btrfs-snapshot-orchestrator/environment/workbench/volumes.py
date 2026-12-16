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
        if previous is None:
            raise ValueError("receiver parent identity mismatch")
    entry = {"receivedUuid": uuid, "parent": parent, "sequence": src["sequence"]}
    if uuid in ledger["received"] and ledger["received"][uuid] != entry:
        raise ValueError("conflicting received volume")
    return entry
