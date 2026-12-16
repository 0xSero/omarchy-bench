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


import configparser, re


def manifest():
    return dict(
        id="bar_2", image="local.invalid/repo@sha256:" + "c" * 64, egress=[], mounts=[]
    )


def bind(s, t):
    return {"source": "/srv/plugins/bar_2/data/" + s, "target": "/data/" + t}


def test_positive(tmp_path):
    q = manifest()
    rows = [
        {"network": n, "port": p}
        for n, p in [
            ("2001:db8::/64", 443),
            ("192.0.2.0/24", 80),
            ("192.0.2.0/24", 80),
            ("10.0.0.1/32", 1),
        ]
    ]
    q.update(egress=rows, mounts=[bind("b", "z"), bind("a", "a")])
    got = call(tmp_path, q)
    assert got["argv"] == [
        "podman",
        "run",
        "--read-only",
        "--cap-drop=ALL",
        "--security-opt=no-new-privileges",
        "--volume",
        "/srv/plugins/bar_2/data/a:/data/a:ro",
        "--volume",
        "/srv/plugins/bar_2/data/b:/data/z:ro",
        q["image"],
    ]
    unit = configparser.ConfigParser()
    unit.read_string(got["unit"])
    assert dict(unit["Service"]) == dict(
        nonewprivileges="yes",
        protectsystem="strict",
        protecthome="yes",
        privatetmp="yes",
    )
    canon = " ".join(got["nft"].split())
    assert (
        canon
        == "table inet plugin_bar_2 { chain output { type filter hook output priority 0; policy drop; ip daddr 10.0.0.1/32 tcp dport 1 accept ip daddr 192.0.2.0/24 tcp dport 80 accept ip6 daddr 2001:db8::/64 tcp dport 443 accept } }"
    )


def test_manifest_rejections(tmp_path):
    q = manifest()
    bad = [
        {"image": "repo:latest"},
        {"image": "repo@sha256:" + "a" * 63},
        {"id": "bad id"},
        {"extra": True},
    ]
    for net, port in [
        ("0.0.0.0/0", 80),
        ("::/0", 3),
        ("192.0.2.9/24", 4),
        ("10.0.0.0/8", True),
        ("10.0.0.0/8", 65536),
    ]:
        bad.append({"egress": [{"network": net, "port": port}]})
    for src, t in [
        ("docker.sock", "a"),
        ("*", "b"),
        ("a/../b", "c"),
        ("a", "sub/./x"),
        ("a", "wild*"),
        ("a//z", "x"),
    ]:
        bad.append({"mounts": [bind(src, t)]})
    for targets in [["nested/file", "nested"], ["one", "one/two"], ["one", "one"]]:
        bad.append({"mounts": [bind("clean", t) for t in targets]})
    for override in bad:
        call(tmp_path, q | override, ok=False)


def test_tenant_ceiling(tmp_path):
    q = manifest()
    q["mounts"] = [bind("tools/small", "bundle/small")]
    q["egress"] = [dict(network="192.0.2.128/25", port=443)]
    ceiling = dict(
        mounts=[bind("tools", "bundle")],
        egress=[dict(network="192.0.2.0/24", port=443)],
    )
    allowed = call(tmp_path, dict(manifest=q, ceiling=ceiling))
    assert allowed == call(tmp_path, q)
    for change in [
        dict(mounts=[bind("tools/other", "bundle/small")]),
        dict(egress=[dict(network="192.0.2.0/23", port=443)]),
        dict(egress=[dict(network="192.0.2.128/25", port=444)]),
    ]:
        call(tmp_path, dict(manifest=q | change, ceiling=ceiling), ok=False)


def test_permuted_rules_and_mounts(tmp_path):
    rng = random.Random(2138)
    q = manifest()
    q["mounts"] = [bind(f"s{i}", f"d{i}") for i in range(7)]
    q["egress"] = [dict(network=f"192.0.2.{i}/32", port=300 + i) for i in range(7)]
    original = call(tmp_path, q)
    assert original["nft"].count(" accept") == 7
    for _ in range(5):
        q["egress"].append(rng.choice(q["egress"]).copy())
        rng.shuffle(q["mounts"])
        rng.shuffle(q["egress"])
        assert call(tmp_path, q) == original


def test_packaged_omarchy_integrity_after_requests():
    assert (
        integrity()
        == "66a557b3da49ec1720c217b6b7b8b20ee6ea3b66748dc0731fb78cad04d6449f"
    )
