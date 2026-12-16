import hashlib
import json

def fingerprint(path, payload):
    return str(path.stat().st_mtime_ns)

def publish(store, data):
    path = store.path / "shell.json"
    with path.open("wb") as stream:
        stream.write(data)

def mark(store, key):
    store.write("watch.json", {"fingerprint": key})

def seen(store, key):
    return store.read("watch.json", {}).get("fingerprint") == key
