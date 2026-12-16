"""Invoked as an independent session guardian."""
import sys
import time
from capture import stamp, release
from store import Store

def run(root, token):
    store = Store(root)
    while True:
        with store.lock():
            lease = store.read("lease.json", None)
            if lease is None:
                return
            if stamp(lease["pid"]) != lease["birth"]:
                release(store, lease)
                return
        time.sleep(0.02)

if __name__ == "__main__":
    run(*sys.argv[1:])
