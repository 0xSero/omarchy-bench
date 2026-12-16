"""Streaming panel client. A failed operation does not poison the stream."""
import json
import subprocess
from pathlib import Path

class Panel:
    def __init__(self, root):
        self.root = root
        self.proc = None

    def __enter__(self):
        program = Path(__file__).with_name("pluginctl")
        self.proc = subprocess.Popen(
            [str(program), "--root", str(self.root)],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            text=True, bufsize=1,
        )
        return self

    def request(self, operation, **fields):
        if self.proc is None:
            raise RuntimeError("panel is closed")
        payload = dict(fields, op=operation)
        self.proc.stdin.write(json.dumps(payload) + chr(10))
        self.proc.stdin.flush()
        line = self.proc.stdout.readline()
        if not line:
            raise ConnectionError("plugin exited")
        response = json.loads(line)
        if not response["ok"]:
            raise ValueError(response["error"])
        return response["result"]

    def __exit__(self, *exc):
        if self.proc is None:
            return
        self.proc.stdin.close()
        try:
            self.proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            self.proc.kill()
            self.proc.wait()
        self.proc.stdout.close()
        self.proc = None
