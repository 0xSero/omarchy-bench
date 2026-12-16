import os
from pathlib import Path
import queue
import resource
import signal
import subprocess
import threading
import time

import pytest


ROOT = Path("/home/omarchy/theme-supervisor")


def until(check, timeout=4):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        value = check()
        if value:
            return value
        time.sleep(0.01)
    raise AssertionError(f"timed out waiting for {check.__name__}")


def processes(prefix):
    """Match only this test's named theme workers and kernel watchers."""
    found = {}
    for entry in Path("/proc").glob("[0-9]*"):
        try:
            args = (entry / "cmdline").read_bytes().split(b"\0")
            if not any(a.startswith(os.fsencode(prefix) + b"/") for a in args):
                continue
            if (entry / "comm").read_text().strip() == "inotifywait":
                found[int(entry.name)] = ("watch", os.fsdecode(args[-2]))
            elif os.fsencode(ROOT / "watch-theme") in args:
                found[int(entry.name)] = ("worker", os.fsdecode(args[-2]))
        except (FileNotFoundError, ProcessLookupError, PermissionError):
            pass
    return found


def fd_targets(pid):
    return [os.readlink(fd) for fd in Path(f"/proc/{pid}/fd").iterdir()]


class Session:
    def __init__(self, path):
        self.path = path
        self.state = path / "state"
        self.themes = [path / f"theme {n}" for n in range(3)]
        for theme in self.themes:
            (theme / "assets").mkdir(parents=True)
            (theme / "palette").write_text("charcoal\n")
        self.messages = queue.Queue()
        self.process = subprocess.Popen(
            [ROOT / "supervise", self.state], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            text=True, start_new_session=True,
            preexec_fn=lambda: resource.setrlimit(resource.RLIMIT_NOFILE, (24, 24)),
        )
        self.reader = threading.Thread(target=self.read, daemon=True)
        self.reader.start()

    def read(self):
        for line in self.process.stdout:
            self.messages.put(line.rstrip("\n"))

    def send(self, *themes):
        self.process.stdin.write("".join(str(theme) + "\n" for theme in themes))
        self.process.stdin.flush()

    def expect(self, message):
        end = time.monotonic() + 4
        seen = []
        while time.monotonic() < end:
            try:
                line = self.messages.get(timeout=max(0.01, end - time.monotonic()))
            except queue.Empty:
                break
            if line == message:
                return
            seen.append(line)
        pytest.fail(f"{message!r} missing (exit={self.process.poll()}, last={seen[-5:]})")

    def ready(self, theme):
        self.expect(f"READY\t{theme}")
        assert (self.state / "active").read_text() == str(theme) + "\n"

    def event(self, theme, name):
        file = theme / "assets" / name
        file.write_text("changed\n")
        self.expect(f"EVENT\t{file}")

    def activate(self, theme):
        self.send(theme)
        self.ready(theme)
        self.event(theme, "initial")

    def stop(self):
        self.process.stdin.close()
        assert self.process.wait(timeout=4) == 0
        self.reader.join(1)
        assert not processes(self.path), "watchers outlived their supervisor"


@pytest.fixture
def service(tmp_path):
    session = Session(tmp_path)
    try:
        yield session
    finally:
        if session.process.poll() is None:
            session.process.kill()
        session.process.wait(timeout=3)
        for pid in processes(tmp_path):
            try:
                os.kill(pid, signal.SIGKILL)
            except ProcessLookupError:
                pass


def test_repeated_reload_keeps_kernel_and_pipe_counts_bounded(service):
    a, b, _ = service.themes
    service.activate(a)
    steady = sorted(t.split(":")[0] for t in fd_targets(service.process.pid))
    for n in range(36):
        theme = (b, a)[n % 2]
        service.send(theme)
        service.ready(theme)
    service.event(a, "after-36-switches")
    current = processes(service.path)
    watches = [pid for pid, (kind, _) in current.items() if kind == "watch"]
    assert len(watches) == 1, current
    assert sum("inotify" in name for name in fd_targets(watches[0])) == 1
    assert sorted(t.split(":")[0] for t in fd_targets(service.process.pid)) == steady
    service.stop()


def test_atomic_activation_during_overlapping_requests(service):
    a, blocked, last = service.themes
    service.activate(a)
    (blocked / "palette").unlink()
    os.mkfifo(blocked / "palette")
    service.send(blocked)
    until(lambda: ("watch", str(blocked)) in processes(service.path).values())
    assert (service.state / "active").read_text().strip() == str(a)
    service.event(a, "while-loading")
    # Independent clients submit atomic, shorter-than-PIPE_BUF records concurrently.
    clients = [threading.Thread(target=os.write, args=(service.process.stdin.fileno(),
               (str(theme) + "\n").encode())) for theme in [a, blocked] * 8]
    for client in clients:
        client.start()
    for client in clients:
        client.join()
    service.send(last)
    service.ready(last)
    service.event(last, "burst-winner")
    until(lambda: list(processes(service.path).values()).count(("watch", str(last))) == 1
          and len(processes(service.path)) == 2)
    service.stop()


def test_killed_worker_reaps_orphans_and_recovers(service):
    a, blocked, c = service.themes
    service.activate(a)
    (blocked / "palette").unlink()
    os.mkfifo(blocked / "palette")
    service.send(blocked)
    old_watch = until(lambda: next((p for p, v in processes(service.path).items()
                                    if v == ("watch", str(blocked)) and
                                    any("inotify" in t for t in fd_targets(p))), None))
    victim = next(p for p, v in processes(service.path).items() if v == ("worker", str(blocked)))
    os.kill(victim, signal.SIGKILL)
    until(lambda: not Path(f"/proc/{old_watch}").exists())
    service.event(a, "after-interruption")
    service.send(c)
    service.ready(c)
    workers = processes(service.path)
    os.kill(next(p for p, v in workers.items() if v == ("worker", str(c))), signal.SIGKILL)
    service.ready(c)
    service.event(c, "after-recovery")
    assert len(processes(service.path)) == 2
    service.stop()


def test_shutdown_preserves_independent_watcher(service):
    a, _, _ = service.themes
    unrelated = service.path / "another-application"
    unrelated.mkdir()
    with subprocess.Popen(["/usr/sbin/inotifywait", "-m", "-e", "close_write", "--format", "%f", unrelated],
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) as observer:
        try:
            assert "Setting up watches" in observer.stderr.readline()
            assert "Watches established" in observer.stderr.readline()
            service.activate(a)
            service.process.stdin.close()
            assert service.process.wait(timeout=4) == 0
            assert not (service.state / "active").exists()
            assert list(processes(service.path)) == [observer.pid]
            (unrelated / "probe").write_text("independent")
            import select
            assert select.select([observer.stdout], [], [], 2)[0]
            assert observer.stdout.readline().strip() == "probe"
        finally:
            observer.kill()
