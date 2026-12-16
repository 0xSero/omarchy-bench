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


import fcntl, time


def setup_tree(state):
    rows = {
        u: {"parent": p, "sequence": i, "readonly": True}
        for i, (u, p) in enumerate(
            [("A", None), ("B", "A"), ("C", "B"), ("F", None), ("Z", None)]
        )
    }
    (state / "source.json").write_text(json.dumps(rows))


def send(st, u, p, ok=True, **kw):
    return call(st, {"op": "send", "uuid": u, "parent": p, **kw}, ok=ok)


@pytest.mark.parametrize("phase", ["after-prepare", "after-receive", "after-publish"])
def test_crash_replay(tmp_path, phase):
    setup_tree(tmp_path)
    send(tmp_path, "A", None)
    send(tmp_path, "B", "A", fault=phase, ok=False)
    assert ("B" in call(tmp_path, {"op": "status"})["received"]) == (
        phase == "after-publish"
    )
    assert (tmp_path / "pending.json").is_file()
    send(tmp_path, "F", None, ok=False)
    call(tmp_path, {"op": "prune", "keep": 0}, ok=False)
    fixed = call(tmp_path, {"op": "recover"})
    assert fixed["received"]["B"] == dict(parent="A", sequence=1, receivedUuid="B")
    assert not (tmp_path / "pending.json").exists()
    assert fixed == send(tmp_path, "B", "A") == call(tmp_path, {"op": "recover"})


def test_retention_and_stale_lock(tmp_path):
    setup_tree(tmp_path)
    (tmp_path / "coordinator.lock").write_text("stale pid")
    for u, p in [("A", None), ("B", "A"), ("C", "B"), ("F", None), ("Z", None)]:
        send(tmp_path, u, p)
    call(tmp_path, {"op": "anchor", "uuid": "B"})
    assert set(call(tmp_path, {"op": "prune", "keep": 1})["received"]) == {
        "A",
        "B",
        "Z",
    }
    assert set(call(tmp_path, {"op": "prune", "keep": 0})["received"]) == {"A", "B"}


def test_receive_side_uuid_and_lock(tmp_path):
    setup_tree(tmp_path)
    send(tmp_path, "A", None)
    p = tmp_path / "ledger.json"
    data = json.loads(p.read_bytes())
    data["received"]["A"]["receivedUuid"] = "other"
    p.write_text(json.dumps(data))
    send(tmp_path, "B", "A", ok=False)
    send(tmp_path, "B", None, ok=False)
    assert not (tmp_path / "pending.json").exists()
    with (
        (tmp_path / "coordinator.lock").open("a") as lock,
        concurrent.futures.ThreadPoolExecutor(1) as pool,
    ):
        fcntl.flock(lock, fcntl.LOCK_EX)
        f = pool.submit(send, tmp_path, "F", None)
        time.sleep(0.20)
        assert not f.done()
        fcntl.flock(lock, fcntl.LOCK_UN)
        assert "F" in f.result()["received"]


def test_recovery_rechecks_parent_after_interruption(tmp_path):
    setup_tree(tmp_path)
    send(tmp_path, "A", None)
    send(tmp_path, "B", "A", fault="after-prepare", ok=False)
    ledger = tmp_path / "ledger.json"
    data = json.loads(ledger.read_bytes())
    data["received"]["A"]["receivedUuid"] = "unexpected"
    ledger.write_text(json.dumps(data))
    call(tmp_path, {"op": "recover"}, ok=False)
    assert call(tmp_path, {"op": "status"}) == data
    assert (tmp_path / "pending.json").is_file()


def test_branching_retention_model(tmp_path):
    rng = random.Random(614)
    for cycle in range(4):
        st = tmp_path / str(cycle)
        st.mkdir()
        rows = {}
        frames = []
        for i in range(18):
            uid = f"volume-{i:02}"
            parent = rng.choice([None, None, *rows]) if rows else None
            rows[uid] = dict(parent=parent, sequence=rng.randrange(5), readonly=True)
            frames.append(dict(op="send", uuid=uid, parent=parent))
        (st / "source.json").write_text(json.dumps(rows))
        anchor = rng.choice(sorted(rows))
        keep = cycle
        frames.extend([dict(op="anchor", uuid=anchor), dict(op="prune", keep=keep)])
        out = bulk(st, frames)[-1]
        roots = sorted(rows, key=lambda u: (rows[u]["sequence"], u), reverse=True)[
            :keep
        ] + [anchor]
        protected = set()
        for uid in roots:
            while uid is not None:
                protected.add(uid)
                uid = rows[uid]["parent"]
        assert set(out["received"]) == protected and out["anchor"] == anchor


def test_packaged_omarchy_integrity_after_requests():
    assert (
        integrity()
        == "66a557b3da49ec1720c217b6b7b8b20ee6ea3b66748dc0731fb78cad04d6449f"
    )
