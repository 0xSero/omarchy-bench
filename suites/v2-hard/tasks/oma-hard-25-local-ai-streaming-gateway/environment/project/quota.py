import time, threading


class Quotas:
    def __init__(self, capacity, rate, clock=time.monotonic):
        if capacity < 1 or rate < 0:
            raise ValueError("invalid limits")
        self.capacity = capacity
        self.rate = rate
        self.clock = clock
        self.accounts = {}
        self.lock = threading.Lock()

    def admit(self, client):
        with self.lock:
            now = self.clock()
            tokens, last = self.accounts.get(self.capacity, (self.capacity, now))
            tokens = min(self.capacity, tokens + max(0, now - last) * self.rate)
            ok = tokens >= 1
            self.accounts[self.capacity] = (tokens - int(ok), now)
            return ok
