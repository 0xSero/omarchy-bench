#!/usr/bin/env python3
"""Read theme requests on stdin and forward notifications from the active worker."""
import ctypes
import os
from pathlib import Path
import selectors
import signal
import subprocess
import sys

STATE = Path(sys.argv[1])
STATE.mkdir(parents=True, exist_ok=True)
WORKER = Path(__file__).with_name("watch-theme")
poller = selectors.DefaultSelector()
poller.register(sys.stdin.buffer, selectors.EVENT_READ, None)
buffers = {sys.stdin.buffer: b""}
active = pending = None
desired = None


def start(theme):
    worker = subprocess.Popen([WORKER, theme], stdout=subprocess.PIPE, start_new_session=True)
    poller.register(worker.stdout, selectors.EVENT_READ, worker)
    buffers[worker.stdout] = b""
    return worker


def retire(worker):
    if worker is None:
        return
    try:
        os.killpg(worker.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    worker.wait()
    # Orphaned grandchildren are adopted by this supervisor.
    while True:
        try:
            os.waitpid(-worker.pid, 0)
        except ChildProcessError:
            break
    poller.unregister(worker.stdout)
    buffers.pop(worker.stdout)
    worker.stdout.close()


def publish(theme):
    tmp = STATE / ".next"
    tmp.write_text(theme + "\n")
    tmp.replace(STATE / "active")
    print("READY", theme, sep="\t", flush=True)


def handle(line, worker):
    global desired, active, pending
    if worker is None:
        if line:
            desired = line
            retire(pending)
            pending = start(desired)
    elif line == "READY\t" + desired and worker is pending:
        retire(active)
        active, pending = pending, None
        publish(desired)
    elif worker is active and line.startswith("EVENT\t"):
        print(line, flush=True)


def serve():
    global active, pending
    while True:
        for key, _ in poller.select(0.05):
            stream, worker = key.fileobj, key.data
            if stream not in buffers:
                continue
            data = os.read(stream.fileno(), 65536)
            if not data:
                if worker is None:
                    return
                continue
            lines = (buffers[stream] + data).split(b"\n")
            buffers[stream] = lines.pop()
            for line in lines:
                handle(os.fsdecode(line), worker)
        if active and active.poll() is not None:
            retire(active)
            active = None
        if pending and pending.poll() is not None:
            retire(pending)
            pending = None
        if desired and active is None and pending is None:
            pending = start(desired)
        elif desired and pending is None and active.args[1] != desired:
            pending = start(desired)


if __name__ == "__main__":
    if ctypes.CDLL(None).prctl(36, 1, 0, 0, 0) != 0:  # PR_SET_CHILD_SUBREAPER
        raise OSError("cannot adopt workers' children")
    try:
        serve()
    finally:
        retire(pending)
        retire(active)
        (STATE / "active").unlink(missing_ok=True)
