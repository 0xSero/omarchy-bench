import json, socket, itertools
from protocol import encode


class Client:
    def __init__(self, path, timeout=4):
        self.conn = socket.socket(socket.AF_UNIX)
        self.conn.settimeout(timeout)
        self.conn.connect(str(path))
        self.reader = self.conn.makefile("rb")
        self.ids = itertools.count(1)

    def receive(self):
        raw = self.reader.readline()
        if not raw:
            raise EOFError("service closed connection")
        return json.loads(raw)

    def call(self, method, **params):
        i = next(self.ids)
        self.conn.sendall(
            encode(dict(jsonrpc="2.0", method=method, params=params, id=i))
        )
        reply = self.receive()
        if reply.get("id") != i:
            raise ValueError("unexpected response id")
        if "error" in reply:
            raise ValueError(reply["error"])
        return reply["result"]

    def close(self):
        self.reader.close()
        self.conn.close()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()
