import base64
import json

HEADER = b"# lock-explorer\n"
PATHS = ("plymouth/theme.conf", "lock/theme.conf", "limine/drop-ins/90-lock.conf",
         "limine/entries/lock.conf")
LEGACY = "plymouth/lock-explorer.conf"

def render(theme):
    payload = json.dumps({"theme":theme},ensure_ascii=False,separators=(",",":"))
    return HEADER + payload.encode() + b"\n"

def capture(store, paths):
    result = {}
    for name in paths:
        path = store.path / name
        result[name] = base64.b64encode(path.read_bytes()).decode() if path.exists() else None
    return result

def restore(store, name, saved):
    if saved is not None:
        store.write_bytes(name, base64.b64decode(saved,validate=True))
    else:
        (store.path/name).unlink(missing_ok=True)

def owned(store, name):
    path = store.path/name
    return path.is_file() and path.read_bytes().startswith(HEADER)
