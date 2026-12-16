"""Linux process-group supervisor for one local sandbox lease."""

import ctypes
import os
import select
import signal
import subprocess
import sys
from pathlib import Path


class Handle:
    def __init__(self, argv):
        self.proc = subprocess.Popen(
            [sys.executable, str(Path(__file__)), str(os.getpid()), *argv],
            start_new_session=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
        )
        self.pid = self.proc.pid
        self.status = None

    def poll(self):
        if self.status is None and select.select([self.proc.stdout], [], [], 0)[0]:
            line = self.proc.stdout.readline()
            self.status = int(line) if line else 1
        return self.status

    def wait(self):
        try:
            return self.proc.wait()
        finally:
            self.proc.stdout.close()


def main(parent, argv):
    def parent_closed(*unused):
        os.killpg(os.getpgrp(), signal.SIGKILL)

    signal.signal(signal.SIGTERM, parent_closed)
    libc = ctypes.CDLL(None, use_errno=True)
    # PR_SET_PDEATHSIG. Verify the parent again to cover fork-to-prctl.
    if libc.prctl(1, signal.SIGTERM, 0, 0, 0) != 0:
        raise OSError(ctypes.get_errno(), "prctl")
    if os.getppid() != parent:
        parent_closed()
    try:
        proc = subprocess.run(
            argv,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        status = proc.returncode
    except OSError:
        status = 127
    print(status, flush=True)
    # Holding the group ID until lease release makes orphan reclamation safe
    # even when the command exits before one of its subprocesses.
    while True:
        signal.pause()


if __name__ == "__main__":
    main(int(sys.argv[1]), sys.argv[2:])
