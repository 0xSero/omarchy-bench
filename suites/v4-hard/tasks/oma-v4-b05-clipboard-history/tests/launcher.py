import json
import os
from contextlib import contextmanager
from pathlib import Path
import subprocess
import sys
import time

root = Path(sys.argv[1])
binary = root / "elephant"
env = dict(
    os.environ,
    XDG_RUNTIME_DIR=str(root / "run"),
    XDG_CACHE_HOME=str(root / "cache"),
    XDG_CONFIG_HOME=str(root / "config"),
    XDG_DATA_HOME=str(root / "ipc-data"),
    XDG_DATA_DIRS=str(root / "system-data"),
    ELEPHANT_PROVIDER_DIR=str(root / "plugins"),
    XDG_CURRENT_DESKTOP="Omarchy:Hyprland",
)


@contextmanager
def daemon():
    log = root / "daemon.log"
    with (
        log.open("w") as stream,
        subprocess.Popen([binary], env=env, stderr=stream) as proc,
    ):
        try:
            sock = Path(env["XDG_RUNTIME_DIR"]) / "elephant/elephant.sock"
            for _ in range(120):
                if proc.poll() is not None:
                    raise RuntimeError(f"daemon exited {proc.returncode}")
                if sock.is_socket() and "clipboard history=" in log.read_text():
                    break
                time.sleep(0.025)
            else:
                raise RuntimeError(f"daemon was not ready: {log.read_text()}")
            yield
        finally:
            proc.terminate()
            proc.wait(timeout=4)


def client(*args):
    return subprocess.check_output([binary, *args], env=env, text=True, timeout=4)


def query(provider, term=""):
    rows = (
        json.loads(row)
        for row in client("query", "--json", f"{provider};{term};20").splitlines()
    )
    return [row["item"] for row in rows if row.get("item")]


# Supply one deterministic text copy at the Wayland command boundary.
tools = root / "tools"
tools.mkdir()
paste = tools / "wl-paste"
paste.write_text("""#!/bin/sh
case "$1/$2" in
  --watch/*) if [ ! -e "$XDG_RUNTIME_DIR/seeded" ]; then
                 touch "$XDG_RUNTIME_DIR/seeded"; echo clipboard-changed
             fi ;;
  -t/text) printf 'Work note for Monday' ;;
  -l/*|--list-types/*) echo text/plain ;;
  *) exit 1 ;;
esac
""")
paste.chmod(0o755)
env["PATH"] = str(tools) + ":" + env["PATH"]


def item(pinned=None):
    for _ in range(80):
        for row in query("clipboard"):
            if row.get("text") == "Work note for Monday":
                if pinned is None or ("pinned" in row.get("state", [])) == pinned:
                    return row
        time.sleep(0.025)
    raise AssertionError(f"missing history entry with pinned={pinned}")


with daemon():
    cache = Path(env["XDG_CACHE_HOME"]) / "elephant/clipboard.gob"
    for _ in range(160):
        if cache.is_file() and cache.stat().st_size:
            break
        time.sleep(0.05)
    else:
        raise AssertionError("initial clipboard event did not reach persistent history")
    row = item(False)
    client("activate", "clipboard;" + row["identifier"] + ";pin;;")
    item(True)
with daemon():
    row = item(True)
    client("activate", "clipboard;" + row["identifier"] + ";unpin;;")
    item(False)
print("PASS clipboard actions and history across a daemon restart")
