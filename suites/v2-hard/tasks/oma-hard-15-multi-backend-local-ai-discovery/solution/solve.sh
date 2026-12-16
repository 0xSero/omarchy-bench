#!/usr/bin/env bash
set -euo pipefail
cd /home/omarchy/workbench
cat > 'processes.py' <<'ORACLE_MODULE'
import re


def base(path):
    return re.split(r"[/\\\\]", path)[-1].lower()


def backend(argv):
    if not argv:
        return None
    exe = base(argv[0])
    if exe == "mise" and argv[1:2] in (["x"], ["exec"]) and "--" in argv[2:]:
        return backend(argv[argv.index("--", 2) + 1 :])
    if exe == "ollama" and argv[1:2] == ["serve"]:
        return "ollama"
    if exe == "vllm" and argv[1:2] == ["serve"]:
        return "vllm"
    if exe in ("python", "python3") and argv[1:3] == [
        "-m",
        "vllm.entrypoints.openai.api_server",
    ]:
        return "vllm"
    return {
        "llama-server": "llama.cpp",
        "lemonade-server": "lemonade",
        "opencode": "opencode",
        "opencode.exe": "opencode",
    }.get(exe)


def ancestry(pid, records):
    chain = []
    visited = {pid}
    parent = records[pid]["ppid"]
    while parent in records:
        if parent in visited:
            loop = chain[chain.index(parent) :] if parent in chain else chain
            return chain, set(loop) | {parent}
        visited.add(parent)
        chain.append(parent)
        parent = records[parent]["ppid"]
    return chain, set()


def services(records):
    rows = {r["pid"]: r for r in records}
    recognized = {pid: backend(r["argv"]) for pid, r in rows.items()}
    lineage = {pid: ancestry(pid, rows) for pid in rows}
    suppress = set().union(*(loop for chain, loop in lineage.values()))
    for pid, (chain, loop) in lineage.items():
        if pid not in suppress and recognized[pid]:
            suppress.update(p for p in chain if recognized[p] == recognized[pid])
    return [
        (rows[p], recognized[p])
        for p in sorted(rows)
        if recognized[p] and p not in suppress
    ]
ORACLE_MODULE
cat > 'endpoints.py' <<'ORACLE_MODULE'
import ipaddress
from urllib.parse import urlsplit


def eligible(url):
    if not isinstance(url, str) or any(c.isspace() or ord(c) < 32 for c in url):
        return False
    if any(c in url for c in ("#", "\\\\")):
        return False
    try:
        split = urlsplit(url)
        if split.scheme not in ("http", "https") or not split.hostname:
            return False
        if any(c in split.netloc for c in ("@", "%")):
            return False
        host = split.hostname
        port = split.port
        expected = "[" + host + "]" if ":" in host else host
        if port is not None:
            expected += ":" + str(port)
        if split.netloc.lower() != expected.lower():
            return False
        if host.lower() == "localhost":
            return True
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False
ORACLE_MODULE
cat > 'models.py' <<'ORACLE_MODULE'
def normalize(reply):
    if not isinstance(reply, dict) or reply.get("status") != 200:
        return []
    found = set()
    for collection, key in (("models", "name"), ("data", "id")):
        values = reply.get(collection, [])
        if isinstance(values, list):
            for row in values:
                if isinstance(row, dict):
                    name = row.get(key)
                    if isinstance(name, str) and name:
                        found.add(name)
    return sorted(found)


def vram(row):
    value = row.get("vramMiB")
    return value if type(value) is int and value >= 0 else None
ORACLE_MODULE
cat > 'capture.py' <<'ORACLE_MODULE'
"""Translate archived procfs records into process-table rows."""

from pathlib import Path


def parent(record, pid):
    # The comm field in proc/PID/stat can contain spaces and closing parens.
    head, sep, tail = record.rpartition(")")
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
ORACLE_MODULE
