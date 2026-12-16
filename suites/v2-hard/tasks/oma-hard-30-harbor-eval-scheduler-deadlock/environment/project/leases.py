import os, json, signal, hashlib
from child import Handle
from pathlib import Path


def start_tick(pid):
    try:
        return Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()[19]
    except (OSError, IndexError):
        return None


def terminate(pid):
    try:
        os.killpg(pid, signal.SIGKILL)
    except ProcessLookupError:
        pass


class Leases:
    def __init__(self, path):
        self.path = path
        path.mkdir(exist_ok=True)

    def recover(self):
        for f in self.path.iterdir():
            if f.suffix == ".tmp":
                f.unlink()
                continue
            data = json.loads(f.read_text())
            pid = data["pid"]
            if data["start"] and start_tick(pid) == data["start"]:
                terminate(pid)
            f.unlink()

    def launch(self, t):
        name = hashlib.sha256(json.dumps(t.key).encode()).hexdigest()
        f = self.path / name
        proc = Handle(t.command)
        try:
            tmp = f.with_suffix(".tmp")
            tmp.write_text(json.dumps(dict(pid=proc.pid, start=start_tick(proc.pid))))
            tmp.replace(f)
        except BaseException:
            terminate(proc.pid)
            proc.wait()
            raise
        return proc, f

    def release(self, proc, path):
        terminate(proc.pid)
        proc.wait()
        path.unlink(missing_ok=True)
