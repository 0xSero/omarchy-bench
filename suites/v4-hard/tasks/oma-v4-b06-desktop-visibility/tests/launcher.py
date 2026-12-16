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
                if sock.is_socket() and "desktop files" in log.read_text():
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


entries = Path(env["XDG_DATA_HOME"]) / "applications"
entries.mkdir(parents=True)
for name, rule in [
    ("Visible", "OnlyShowIn=Hyprland;"),
    ("Excluded", "NotShowIn=Hyprland;"),
    ("Ordinary", ""),
    ("Partial", "OnlyShowIn=Hypr;"),
]:
    (entries / (name + ".desktop")).write_text(
        "[Desktop Entry]\nType=Application\n"
        "Exec=true\nName=Workbench " + name + "\n" + rule + "\n"
    )
with daemon():
    for search in ("", "workbench"):
        labels = sorted(
            item["text"]
            for item in query("desktopapplications", search)
            if item["text"].startswith("Workbench ")
        )
        assert labels == ["Workbench Ordinary", "Workbench Visible"], (search, labels)
print("PASS desktop visibility through the launcher socket")
