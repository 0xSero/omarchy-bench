import time, threading
from concurrent.futures import ThreadPoolExecutor


class Workers:
    def __init__(self, leases, ledger, stopped):
        self.leases = leases
        self.ledger = ledger
        self.stopped = stopped
        self.guard = threading.Lock()
        self.active = set()

    def progress(self):
        # The result journal and active registry share a consistent observation.
        with self.ledger.lock:
            with self.guard:
                return dict(active=sorted(self.active), completed=len(self.ledger.done))

    def deactivate(self, key):
        with self.guard:
            self.active.discard(key)

    def one(self, t):
        if self.stopped.is_set():
            return
        proc, path = self.leases.launch(t)
        with self.guard:
            self.active.add(t.key)
        deadline = time.monotonic() + t.timeout
        try:
            while not self.stopped.is_set():
                code = proc.poll()
                if code is not None:
                    self.ledger.record(t, "pass" if code == 0 else "fail")
                    return
                if time.monotonic() >= deadline:
                    self.timeout(t)
                    return
                self.stopped.wait(0.01)
        finally:
            if not self.stopped.is_set():
                self.leases.release(proc, path)
            self.deactivate(t.key)

    def timeout(self, t):
        with self.guard:
            if t.key in self.active:
                self.ledger.record(t, "timeout")

    def run(self, trials, n):
        with ThreadPoolExecutor(n) as pool:
            list(pool.map(self.one, trials))
