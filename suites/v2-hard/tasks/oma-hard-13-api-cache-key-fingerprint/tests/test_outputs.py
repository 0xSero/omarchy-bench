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


import hashlib
import fcntl
import time


def req(key="user-test-alpha", **k):
    return dict(dict(provider="cloud:local", account="☀", key=key, now=40, ttl=5), **k)


def test_rotation_and_presentation(tmp_path):
    env = {"USAGE_CURRENCY": "EUR"}
    (tmp_path / "config.toml").write_text('[display]\ncurrency="PLN"')
    for key, value in [("test:☁", 0), ("test\n2", 48)]:
        q = req(key, reading=value)
        assert call(tmp_path, q, env=env) == {
            "currency": "PLN",
            "reading": value,
            "hit": False,
        }
        assert call(tmp_path, q | {"now": 44, "currency": "CAD"}, env=env) == {
            "currency": "CAD",
            "reading": value,
            "hit": True,
        }
        assert call(tmp_path, q | {"now": 45}, env=env)["hit"] is False
        for file in tmp_path.glob("*"):
            assert key.encode() not in file.read_bytes()
        assert (
            hashlib.sha256(key.encode()).hexdigest()
            in (tmp_path / "cache.json").read_text()
        )
    assert (tmp_path / "cache.json").stat().st_mode & 0o777 == 0o600
    for p, a, v in [("a:b", "c", 1), ("a", "b:c", 2)]:
        assert not call(tmp_path, req(provider=p, account=a, reading=v))["hit"]


def test_serialized_refresh_after_lock_wait(tmp_path):
    lock = (tmp_path / "cache.lock").open("a+")
    fcntl.flock(lock, fcntl.LOCK_EX)
    requests = [req(provider=f"p{i}", reading=i) for i in range(12)]
    with concurrent.futures.ThreadPoolExecutor(12) as pool:
        futures = [pool.submit(call, tmp_path, q) for q in requests]
        time.sleep(0.35)
        assert not any(f.done() for f in futures)
        fcntl.flock(lock, fcntl.LOCK_UN)
        assert all(not f.result()["hit"] for f in futures)
    for q in requests:
        assert (
            call(tmp_path, {k: v for k, v in q.items() if k != "reading"})["reading"]
            == q["reading"]
        )
    before = (tmp_path / "cache.json").read_bytes()
    old = (tmp_path / "cache.json").open("rb")
    call(tmp_path, req("next", reading=5))
    assert old.read() == before
    (tmp_path / "cache.json").write_bytes(b"partial{")
    call(tmp_path, req(reading=4), ok=False)
    assert (tmp_path / "cache.json").read_bytes() == b"partial{"


def test_relaunch_resolves_inherited_credentials(tmp_path):
    (tmp_path / "config.toml").write_text(
        '[profiles.base]\nprovider="local"\naccount="default"\ncredentialEnv="TEST_WIDGET_TOKEN"\n[profiles.tray]\nextends="base"\naccount="tray"\n'
    )
    q = dict(profile="tray", now=2, ttl=20)
    for value, reading in [("MOCK_COLD", 2), ("MOCK_ROTATED", 31)]:
        env = {"TEST_WIDGET_TOKEN": value}
        assert call(tmp_path, q | {"reading": reading}, env=env)["hit"] is False
        assert call(tmp_path, q, env=env)["reading"] == reading
    assert (
        call(
            tmp_path,
            req(key="MOCK_ROTATED", provider="local", account="tray", now=2, ttl=20),
        )["reading"]
        == 31
    )
    assert b"MOCK_" not in (tmp_path / "cache.json").read_bytes()
    with (tmp_path / "config.toml").open("a") as out:
        out.write('[profiles.loop]\nextends="loop"\n')
    call(tmp_path, q | {"profile": "loop"}, ok=False)


def test_account_churn_replay(tmp_path):
    rng = random.Random(1113)
    records, requests, expected = {}, {}, []
    frames = []
    for i in range(60):
        ident = (
            rng.choice(["a:b", "a", "a/b"]),
            rng.choice(["b:c", "c", "x"]),
            rng.choice(["TEST_A", "TEST_B"]),
        )
        now = i // 4
        ttl = rng.randrange(5)
        entry = records.get(ident)
        hit = entry is not None and now < entry[0] + ttl
        if not hit:
            records[ident] = (now, i)
        frames.append(
            dict(
                provider=ident[0],
                account=ident[1],
                key=ident[2],
                now=now,
                ttl=ttl,
                reading=i,
                currency="USD",
            )
        )
        expected.append(dict(hit=hit, reading=records[ident][1], currency="USD"))
    assert bulk(tmp_path, frames) == expected


def test_packaged_omarchy_integrity_after_requests():
    assert (
        integrity()
        == "66a557b3da49ec1720c217b6b7b8b20ee6ea3b66748dc0731fb78cad04d6449f"
    )
