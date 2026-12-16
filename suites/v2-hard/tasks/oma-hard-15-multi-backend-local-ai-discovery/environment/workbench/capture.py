"""Translate archived procfs records into process-table rows."""

from pathlib import Path


def parent(record, pid):
    # The comm field in proc/PID/stat can contain spaces and closing parens.
    head, sep, tail = record.partition(")")
    if not sep or head.split(" ", 1)[0] != str(pid):
        raise ValueError("invalid proc stat")
    fields = tail.split()
    if len(fields) < 2:
        raise ValueError("truncated stat")
    return int(fields[1])


def command(path):
    raw = path.read_bytes()
    if not raw:
        return []
    parts = raw.split(b"\0")
    if parts[-1] == b"":
        parts.pop()
    return [p.decode("utf-8") for p in parts]


def expand(request, state):
    if "procRoot" not in request:
        return request
    root = Path(request["procRoot"])
    rows = []
    for path in root.iterdir():
        if not path.name.isascii() or not path.name.isdecimal() or path.is_symlink():
            continue
        pid = int(path.name)
        try:
            cmd = command(path / "cmdline")
            ppid = parent((path / "stat").read_text(), pid)
        except (OSError, ValueError):
            # A process can disappear while the inventory is captured.
            continue
        metrics = request.get("metrics", {}).get(str(pid), {})
        rows.append(
            {
                "pid": pid,
                "ppid": ppid,
                "argv": cmd,
                "url": metrics.get("url"),
                "vramMiB": metrics.get("vramMiB"),
            }
        )
    return dict(request, processes=rows)
