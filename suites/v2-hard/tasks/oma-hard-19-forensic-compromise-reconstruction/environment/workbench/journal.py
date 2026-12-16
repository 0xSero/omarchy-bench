import hashlib
import json


def rows(root, file):
    with (root / file).open() as stream:
        return [json.loads(line) for line in stream if line.strip()]


def chain(root):
    capture = json.loads((root / "capture.json").read_text())
    known = {}
    for record in rows(root, "journal.jsonl"):
        digest = record.pop("hash")
        raw = json.dumps(record, sort_keys=True, separators=(",", ":")).encode()
        if record["boot"] == capture["boot"] and digest not in known:
            known[digest] = record
    events = []
    current = capture["head"]
    seen = set()
    while current != "0" * 64:
        if current in seen or current not in known:
            raise ValueError("unanchored journal")
        seen.add(current)
        event = known[current]
        events.append(event)
        current = event["prev"]
    events.reverse()
    if not events:
        raise ValueError("empty case")
    if any(
        b["seq"] != a["seq"] + 1 or b["at"] <= a["at"]
        for a, b in zip(events, events[1:])
    ):
        raise ValueError("invalid event order")
    return events
