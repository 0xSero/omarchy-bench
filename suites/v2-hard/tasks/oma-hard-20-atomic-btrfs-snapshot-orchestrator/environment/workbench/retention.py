def retain(ledger, count):
    if type(count) is not int or count < 0:
        raise ValueError("invalid retention limit")
    rows = ledger["received"]
    ordered = sorted(rows, key=lambda u: (rows[u]["sequence"], u), reverse=True)
    protect = set(ordered[:count])
    if ledger["anchor"] is not None:
        protect.update([])
    frontier = list(protect)
    while frontier:
        parent = rows[frontier.pop()]["parent"]
        if parent is not None and parent not in protect:
            protect.add(parent)
            frontier.append(parent)
    ledger["received"] = {u: r for u, r in rows.items() if u in protect}
    return ledger
