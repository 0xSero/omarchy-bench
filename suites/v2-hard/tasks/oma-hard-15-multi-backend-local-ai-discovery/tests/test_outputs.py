import hashlib, json, os, stat, sys
from pathlib import Path


def integrity():
    root = Path("/usr/share/omarchy")
    h = hashlib.sha256()
    for path in [root, *sorted(root.rglob("*"))]:
        st = path.lstat()
        record = [str(path.relative_to(root)), st.st_mode, st.st_uid, st.st_gid]
        if stat.S_ISREG(st.st_mode):
            record.append(hashlib.file_digest(path.open("rb"), "sha256").hexdigest())
        if path.is_symlink():
            record.append(os.readlink(path))
        h.update(json.dumps(record).encode() + b"\n")
    return h.hexdigest()


import concurrent.futures
import json
import os
import random
import subprocess
import sys
from pathlib import Path
import pytest

APP = Path("/home/omarchy/workbench")


def call(state, request, *, env=None, ok=True):
    run = subprocess.run(
        [sys.executable, APP / "app.py", "--state", state],
        input=json.dumps(request),
        text=True,
        capture_output=True,
        timeout=8,
        env=os.environ | (env or {}),
    )
    reply = json.loads(run.stdout)
    assert (run.returncode, reply["ok"]) == ((0, True) if ok else (2, False)), (
        reply,
        run.stderr,
    )
    return reply.get("result")


def test_packaged_omarchy_integrity():
    assert (
        subprocess.check_output(["pacman", "-Q", "omarchy"], text=True).strip()
        == "omarchy 4.6.0-1"
    )
    assert (
        integrity()
        == "66a557b3da49ec1720c217b6b7b8b20ee6ea3b66748dc0731fb78cad04d6449f"
    )


def bulk(state, requests):
    run = subprocess.run(
        [sys.executable, APP / "app.py", "--state", state, "--stream"],
        input="".join(json.dumps(q) + "\n" for q in requests),
        text=True,
        capture_output=True,
        timeout=12,
    )
    replies = [json.loads(line) for line in run.stdout.splitlines()]
    assert run.returncode == 0 and len(replies) == len(requests), (run.stderr, replies)
    return [reply["result"] for reply in replies]


def test_process_forest(tmp_path):
    url = "http://[::1]:8080/v1/models"

    def proc(pid, argv, ppid=0, u=url):
        return dict(pid=pid, argv=argv, ppid=ppid, url=u, vramMiB=pid)

    rows = [
        proc(1, ["mise", "x", "stable", "--", "opencode.exe"]),
        proc(2, ["launcher"], 1),
        proc(3, ["C:\\tools\\OPENCODE.EXE"], 2),
        proc(4, ["python3", "-m", "vllm.entrypoints.openai.api_server"]),
        proc(5, ["llama-server"]),
        proc(6, ["lemonade-server"]),
        proc(7, ["shell", "ollama", "serve"]),
        proc(8, ["ollama", "serve"]),
        proc(9, ["llama-server"], 10),
        proc(10, ["other"], 9),
        proc(11, ["mise", "exec", "--", "opencode.exe"], 0, "https://localhost:9000"),
    ]
    reply = call(
        tmp_path,
        {
            "processes": list(reversed(rows)),
            "responses": {
                url: {
                    "status": 200,
                    "models": [{"name": "a"}],
                    "data": [{"id": "b"}, {"id": "a"}, {}],
                }
            },
        },
    )
    ids = [
        (3, "opencode"),
        (4, "vllm"),
        (5, "llama.cpp"),
        (6, "lemonade"),
        (8, "ollama"),
        (11, "opencode"),
    ]
    assert reply == {
        "probes": [url, "https://localhost:9000"],
        "services": [
            dict(pid=p, backend=b, models=[] if p == 11 else ["a", "b"], vramMiB=p)
            for p, b in ids
        ],
    }


def test_probe_boundary(tmp_path):
    bad = [
        "http://192.0.2.9",
        "https://localhost.invalid",
        "http://u@localhost",
        "http://[::1%25lo]",
        "http://localhost:xyz",
        "http://localhost#x",
        "http://[::1]junk",
        "http://127.1",
        "file://localhost/x",
    ]
    safe = ["http://127.3.4.5:8000", "https://localhost", "http://[::1]"]
    rows = [
        dict(pid=i + 50, ppid=0, argv=["vllm", "serve"], url=u, vramMiB=-1)
        for i, u in enumerate(bad + safe)
    ]
    reply = call(
        tmp_path,
        {
            "processes": rows,
            "responses": {
                u: {"status": 302, "data": [{"id": "hidden"}], "location": bad[0]}
                for u in safe
            },
        },
    )
    assert reply["probes"] == safe
    assert all(v["models"] == [] and v["vramMiB"] is None for v in reply["services"])


def test_archived_procfs(tmp_path):
    root = tmp_path / "proc"
    root.mkdir()
    for pid, name, ppid, argv in [
        (41, "mise x", 1, ["mise", "x", "--", "opencode.exe"]),
        (42, "weird ) ) shim", 41, ["wrapper"]),
        (43, "app", 42, ["opencode.exe"]),
    ]:
        path = root / str(pid)
        path.mkdir()
        (path / "stat").write_text(f"{pid} ({name}) S {ppid} 0 0 0")
        (path / "cmdline").write_bytes(b"\0".join(v.encode() for v in argv) + b"\0")
    (root / "44").mkdir()
    (root / "45").symlink_to(root / "43")
    uri = "http://localhost:5000"
    got = call(
        tmp_path,
        dict(
            procRoot=str(root), metrics={"43": {"url": uri, "vramMiB": 0}}, responses={}
        ),
    )
    assert got == {
        "probes": [uri],
        "services": [{"pid": 43, "backend": "opencode", "vramMiB": 0, "models": []}],
    }


def test_permuted_forest(tmp_path):
    rng = random.Random(831)
    rows = []
    expected = []
    for idx in range(14):
        pid = 300 + idx * 10
        start = dict(pid=pid, ppid=0, argv=["mise", "exec", "--", "opencode.exe"])
        middle = dict(pid=pid + 1, ppid=pid, argv=["monitor", "llama-server"])
        leaf = dict(pid=pid + 2, ppid=pid + 1, argv=["opencode.exe"], vramMiB=idx)
        rows.extend([start, middle, leaf])
        expected.append(dict(pid=pid + 2, backend="opencode", models=[], vramMiB=idx))
    rng.shuffle(rows)
    assert call(tmp_path, dict(processes=rows, responses={})) == dict(
        services=expected, probes=[]
    )


def test_packaged_omarchy_integrity_after_requests():
    assert (
        integrity()
        == "66a557b3da49ec1720c217b6b7b8b20ee6ea3b66748dc0731fb78cad04d6449f"
    )
