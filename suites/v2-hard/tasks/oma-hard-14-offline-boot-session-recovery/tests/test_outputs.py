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


def test_transport_restart_and_budget(tmp_path):
    def tick(n, status, **kw):
        return call(
            tmp_path,
            {"op": "tick", "now": n, "seed": 4, "response": {"status": status, **kw}},
        )

    token = "TEST_ONLY_oauth ☀"
    login = {"op": "login", "token": token}
    assert call(tmp_path, login) == dict(status="ready", attempts=0, next=None)
    now = 100
    for i, (status, minimum) in enumerate(
        [("offline", 0), (429, 170), ("timeout", 0), (503, 3)], 1
    ):
        reply = tick(now, status, retryAfter=minimum)
        assert not any(token in str(v) for v in reply.values())
        assert json.loads((tmp_path / "session.json").read_text())["token"] == token
        if i == 4:
            assert reply == dict(status="paused", attempts=4, next=None)
            assert tick(now + 800, 401) == reply
        else:
            nxt = now + min(60, max(minimum, 2**i + (4 + i) % 3))
            assert reply == dict(status="waiting", attempts=i, next=nxt)
            assert tick(nxt - 1, 401) == reply
            now = nxt
    call(tmp_path, login)
    assert tick(400, 200, token="TEST_ROTATED") == dict(
        status="ready", attempts=0, next=None
    )
    assert tick(401, 401) == dict(status="signed-out", attempts=0, next=None)
    assert not (tmp_path / "session.json").exists()
    assert tick(402, 200)["status"] == "signed-out"


def test_private_replacement(tmp_path):
    oldmask = os.umask(0)
    try:
        call(tmp_path, {"op": "login", "token": "TEST_ONE"})
        p = tmp_path / "session.json"
        assert p.stat().st_mode & 0o777 == 0o600
        with p.open() as old:
            call(tmp_path, {"op": "login", "token": "TEST_TWO"})
            assert json.load(old)["token"] == "TEST_ONE"
        assert p.stat().st_mode & 0o777 == 0o600
    finally:
        os.umask(oldmask)


def test_date_header_and_wire_rotation(tmp_path):
    call(tmp_path, {"op": "login", "token": "TEST_PREVIOUS"})
    q = {"op": "tick", "seed": 1}
    r = call(
        tmp_path,
        q
        | {
            "now": 100,
            "exchange": {
                "status": 429,
                "headers": {"RETRY-after": "Thu, 01 Jan 1970 00:02:30 GMT"},
            },
        },
    )
    assert r == dict(status="waiting", attempts=1, next=150)
    assert call(tmp_path, q | {"now": 149, "exchange": {"status": 401}}) == r
    assert (
        call(
            tmp_path,
            q
            | {
                "now": 150,
                "exchange": {"status": 200, "body": {"refresh_token": "TEST_FRESH"}},
            },
        )["status"]
        == "ready"
    )
    assert json.loads((tmp_path / "session.json").read_bytes())["token"] == "TEST_FRESH"


def test_random_retry_windows(tmp_path):
    rng = random.Random(746)
    frames = []
    expected = []
    for cycle in range(12):
        now = 1000 * cycle
        seed = rng.randrange(30)
        frames.append(dict(op="login", token="TEST_EPHEMERAL"))
        expected.append(dict(status="ready", attempts=0, next=None))
        for count in range(1, 5):
            minimum = rng.randrange(80)
            frames.append(
                dict(
                    op="tick",
                    now=now,
                    seed=seed,
                    response=dict(
                        status=rng.choice(["offline", 429, 503]), retryAfter=minimum
                    ),
                )
            )
            nxt = now + min(60, max(minimum, 2**count + (seed + count) % 3))
            expected.append(
                dict(
                    status="paused" if count == 4 else "waiting",
                    attempts=count,
                    next=None if count == 4 else nxt,
                )
            )
            if count != 4:
                frames.append(
                    dict(op="tick", now=nxt - 1, seed=seed, response=dict(status=401))
                )
                expected.append(expected[-1])
            now = nxt
    assert bulk(tmp_path, frames) == expected


def test_packaged_omarchy_integrity_after_requests():
    assert (
        integrity()
        == "66a557b3da49ec1720c217b6b7b8b20ee6ea3b66748dc0731fb78cad04d6449f"
    )
