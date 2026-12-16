import os
from artifacts import capture, restore

def begin(store, paths):
    snapshot = capture(store, paths)
    store.write("transaction.json", snapshot)

def clear(store):
    (store.path/"transaction.json").unlink(missing_ok=True)
    store.sync(store.path)

def recover(store):
    if (store.path/"transaction.json").exists():
        clear(store)

def boundary(request, index):
    if request.get("cut_after") == index:
        os._exit(73)
