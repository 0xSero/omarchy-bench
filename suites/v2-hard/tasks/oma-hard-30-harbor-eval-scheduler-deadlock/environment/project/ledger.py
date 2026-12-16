import json, os, threading


class Ledger:
    def __init__(self, path, resume):
        self.path = path
        self.lock = threading.RLock()
        self.done = {}
        raw = path.read_bytes() if path.exists() else b""
        if raw and not resume:
            raise ValueError("refusing existing results")
        last = raw.rfind(b"\n") + 1
        for line in raw[:last].splitlines():
            r = json.loads(line)
            if r["status"] not in ("pass", "fail", "timeout") or r["reward"] != int(
                r["status"] == "pass"
            ):
                raise ValueError("invalid terminal record")
            key = r["split"], r["id"], r["attempt"]
            self.done[key] = r
        if last < len(raw):
            with path.open("r+b") as f:
                f.truncate(len(raw))

    def record(self, t, status):
        row = dict(
            split=t.split,
            id=t.id,
            attempt=t.attempt,
            status=status,
            reward=int(status == "pass"),
        )
        with self.lock:
            if t.key in self.done:
                return
            with self.path.open("ab") as stream:
                stream.write((json.dumps(row, ensure_ascii=False) + "\n").encode())
                stream.flush()
                os.fsync(stream.fileno())
            self.done[t.key] = row

    def summary(self, trials):
        result = {}
        for split in ("dev", "holdout"):
            rows = [
                r
                for k, r in self.done.items()
                if k in trials and (split == "dev" or r["split"] == split)
            ]
            total = len(rows)
            passed = sum(r["reward"] for r in rows)
            result[split] = dict(
                total=total, passed=passed, mean=passed / total if total else 0
            )
        return result
