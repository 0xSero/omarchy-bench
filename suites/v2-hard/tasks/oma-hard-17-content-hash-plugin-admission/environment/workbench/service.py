from git_tree import expand, entries
import hashlib
import json
import re
from contextlib import closing
from pathlib import Path
import sources
import index
from tree import collect, fingerprint


def handle(request, state):
    request = expand(request, state)
    plugin = request["id"]
    if not re.fullmatch(r"[a-z][a-z0-9.-]*", plugin):
        raise ValueError("invalid plugin id")
    with closing(index.connect(state)) as db:
        if request["op"] == "read":
            return index.view(db, plugin)
        if request["op"] != "install":
            raise ValueError("unknown request")
        path = Path(request["source"])
        stream = (
            entries(path, request["commit"])
            if "commit" in request
            else sources.read(path)
        )
        files = collect(stream)
        digest = (
            fingerprint(files)
            if path.is_dir()
            else hashlib.sha256(path.read_bytes()).hexdigest()
        )
        if (
            digest != request["expected"]
            or json.loads(files["plugin.json"])["id"] != plugin
        ):
            raise ValueError("identity mismatch")
        index.install(db, plugin, files, request.get("fault"))
        return {"id": plugin, "digest": digest, "count": len(files)}
