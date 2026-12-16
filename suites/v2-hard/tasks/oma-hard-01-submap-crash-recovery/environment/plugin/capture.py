import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).parent
def dispatch(store, kind, value):
    subprocess.run([HERE/"hyprctl", store.path, "dispatch", kind, value], check=True)

def stamp(pid):
    try:
        # Everything after the final ')' is independent of the process label.
        fields = Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()
        return None if fields[0] == "Z" else fields[19]
    except (OSError, IndexError):
        return None

def release(store, lease):
    dispatch(store, "submap", "reset")
    store.write("lease.json", None)

def monitor(store, lease):
    pass
