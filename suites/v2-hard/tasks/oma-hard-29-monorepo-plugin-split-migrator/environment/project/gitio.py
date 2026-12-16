import subprocess
from pathlib import Path


class Git:
    def __init__(self, path):
        self.path = path

    def call(self, *args, data=None, env=None):
        p = subprocess.run(
            ["git", "-C", str(self.path), *args],
            input=data,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=env,
        )
        if p.returncode:
            raise ValueError(p.stderr.decode(errors="replace"))
        return p.stdout

    def oid(self, *args, **kwargs):
        return self.call(*args, **kwargs).decode("ascii").strip()

    def read(self, kind, oid):
        return self.call("cat-file", kind, oid)

    def write(self, kind, data):
        return self.oid("hash-object", "-t", kind, "-w", "--stdin", data=data)

    def entries(self, rev, prefix):
        for record in self.call(
            "ls-tree", "-rz", "--full-tree", rev, "--", prefix + "/"
        ).split(b"\0"):
            if record:
                info, path = record.split(b"\t", 1)
                mode, kind, oid = info.decode().split()
                yield "100644", kind, oid, path.decode()[len(prefix) + 1 :]
