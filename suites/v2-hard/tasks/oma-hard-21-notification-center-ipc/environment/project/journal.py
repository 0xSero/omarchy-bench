import json, os, tempfile
from pathlib import Path


class Journal:
    def __init__(self, path, capacity):
        self.path = Path(path)
        if capacity < 1:
            raise ValueError("capacity")
        self.capacity = capacity
        try:
            state = json.loads(self.path.read_text())
        except FileNotFoundError:
            state = {"items": [], "next": 1, "dnd": False}
        self.items = state["items"]
        self.next = state["next"]
        self.dnd = state["dnd"]

    def save(self):
        state = dict(items=self.items, next=self.next, dnd=self.dnd)
        with tempfile.NamedTemporaryFile(
            dir=self.path.parent, delete=False, mode="w"
        ) as stream:
            json.dump(state, stream)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(stream.name, self.path)

    def append(self, record):
        record = dict(record, id=self.next)
        self.next += 1
        self.items = (self.items + [record])[: self.capacity]
        self.save()
        return record

    def groups(self):
        result = {}
        for record in self.items:
            result.setdefault(record["app"], []).append(record.copy())
        return result
