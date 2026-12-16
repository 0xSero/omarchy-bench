import json
from contextlib import nullcontext
from document import normalize, export
from watcher import fingerprint, mark, seen, publish

def handle(store, request):
    op = request["op"]
    if op not in ("patch","notify"):
        raise ValueError("unknown watcher action")
    path = store.path / "shell.json"
    with nullcontext():
        raw = path.read_bytes()
        doc = json.loads(raw)
        key = fingerprint(path, raw)
        if op == "notify" and seen(store, key):
            return dict(changed=False, config=doc)
        if op == "patch":
            fields = request["fields"]
            if not isinstance(fields,dict):
                raise ValueError("fields is not an object")
            doc.update(fields)
        normalized = normalize(doc)
        data = export(normalized)
        mark(store, key)
        publish(store, data)
        return dict(changed=True, config=normalized)
