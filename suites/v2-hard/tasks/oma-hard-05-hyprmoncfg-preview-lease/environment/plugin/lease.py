import os
import subprocess
import sys
import time
from pathlib import Path
from store import Store

def now():
    return time.monotonic_ns() // 1000000

def display(store):
    return store.read("display.json", {"profile":"native"})

def switch(store, name):
    state = display(store)
    state["profile"] = name
    store.write("display.json", state)

def expire(store):
    lease = store.read("preview.json", None)
    if lease and now() >= lease["deadline"]:
        store.write("preview.json", None)
        return None
    return lease

def arm(store, token, deadline):
    pass

if __name__ == "__main__":
    root, token, deadline = sys.argv[1:]
    time.sleep(max(0,(int(deadline)-now())/1000))
    store = Store(root)
    with store.lock():
        expire(store)
