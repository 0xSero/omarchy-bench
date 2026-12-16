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


import copy


def test_evidence_matrix(tmp_path):
    base = dict(
        repo="local/repo",
        plugins=["screen", "bar"],
        commit="a" * 40,
        policy="3",
        mode="selective",
        scannedAt=10,
        outcome="review-required",
        findings=[],
        capabilities=["clipboard", "display"],
        complete=True,
        error=None,
    )
    review = dict(base, eventId="e", reviewer="m", requestedAt=11, reviewedAt=12)
    event = dict(
        id="e",
        repo=base["repo"],
        label="maintainer-verified",
        actor="m",
        at=11,
        write=True,
        revoked=False,
    )
    source = dict(
        id="x",
        repo=base["repo"],
        plugins=base["plugins"],
        listingValidatedCommit="a" * 40,
        upstreamObservedCommit="a" * 40,
        baseline=base,
        review=review,
    )

    def check(s, events, method, status="Snapshot verified", visible=True):
        reply = call(
            tmp_path,
            dict(
                sources=[s], policy={"version": "3", "mode": "selective"}, events=events
            ),
        )
        assert reply == [dict(id="x", snapshot=method, status=status, visible=visible)]

    check(source, [event], "maintainer-reviewed")
    bad = lambda s, es: check(s, es, "none", "Unverified", False)
    for field, val in [
        ("policy", "old"),
        ("mode", "audit"),
        ("findings", ["code"]),
        ("commit", "b" * 40),
        ("plugins", ["bar"]),
        ("error", "timeout"),
        ("complete", False),
    ]:
        s = copy.deepcopy(source)
        s["baseline"][field] = val
        s["review"][field] = val
        bad(s, [event])
    bad(dict(source, verified=True, baseline={}), [])
    for field in (
        "policy",
        "capabilities",
        "scannedAt",
        "plugins",
        "repo",
        "outcome",
        "requestedAt",
        "reviewer",
    ):
        bad(dict(source, review=dict(review, **{field: None})), [event])
    for events in [
        [],
        [event, event],
        [dict(event, revoked=True)],
        [dict(event, write=False)],
        [dict(event, at=10)],
    ]:
        bad(source, events)
    for obs, st, vis in [
        (None, "Snapshot verified", False),
        ("d" * 40, "Update unverified", False),
        ("a" * 40, "Snapshot verified", True),
    ]:
        check(
            dict(
                source,
                upstreamObservedCommit=obs,
                baseline=dict(base, outcome="passed", capabilities=[]),
            ),
            [],
            "automatic",
            st,
            vis,
        )
    s = dict(
        source,
        review=dict(
            review,
            plugins=list(reversed(base["plugins"])),
            capabilities=list(reversed(base["capabilities"])),
        ),
    )
    check(s, [event], "maintainer-reviewed")


def test_export_cannot_vouch_for_unlisted_sibling(tmp_path):
    sha = "c" * 40
    baseline = dict(
        repo="desk",
        plugins=["one", "two"],
        commit=sha,
        policy="v",
        mode="strict",
        scannedAt=1,
        outcome="passed",
        findings=[],
        capabilities=[],
        complete=True,
        error=None,
    )
    registry = dict(
        repo="desk",
        plugins=["two", "one"],
        baseline=baseline,
        listingValidatedCommit=sha,
    )
    cards = [dict(repo="desk", id=k, verified=True) for k in ("two", "three", "one")]
    checks = [
        dict(repo="desk", sequence=s, commit=c)
        for s, c in ((7, "d" * 40), (7, "d" * 40), (2, sha))
    ]
    exp = dict(registry=[registry], cards=cards, checks=checks)
    q = dict(export=exp, policy=dict(version="v", mode="strict"), events=[])
    rows = call(tmp_path, q)
    assert [(r["id"], r["status"], r["visible"]) for r in rows] == [
        ("two", "Update unverified", False),
        ("three", "Unverified", False),
        ("one", "Update unverified", False),
    ]
    checks.append(dict(repo="desk", sequence=7, commit=sha))
    call(tmp_path, q, ok=False)


def test_deterministic_source_permutations(tmp_path):
    rng = random.Random(36750)
    sources, expected = [], []
    for i in range(70):
        sha = f"{rng.getrandbits(160):040x}"
        repo = "repo/" + str(i)
        plugins = ["a" + str(i), "b" + str(i)]
        baseline = dict(
            repo=repo,
            plugins=plugins,
            commit=sha,
            policy="current",
            mode="strict",
            scannedAt=i,
            outcome="passed",
            findings=[],
            capabilities=[],
            complete=True,
            error=None,
        )
        obs = rng.choice([None, sha, "f" * 40])
        issue = rng.choice(
            [None, "policy", "capabilities", "error", "complete", "commit", "mode"]
        )
        if issue:
            baseline[issue] = {"capabilities": ["display"], "complete": False}.get(
                issue, "mismatch"
            )
        sources.append(
            dict(
                id=repo,
                repo=repo,
                plugins=plugins[::-1],
                listingValidatedCommit=sha,
                upstreamObservedCommit=obs,
                baseline=baseline,
                verified=bool(i % 2),
            )
        )
        status = (
            "Unverified"
            if issue
            else "Update unverified"
            if obs and obs != sha
            else "Snapshot verified"
        )
        expected.append(
            dict(
                id=repo,
                snapshot="none" if issue else "automatic",
                status=status,
                visible=not issue and obs == sha,
            )
        )
    assert (
        call(
            tmp_path,
            dict(
                sources=sources,
                events=[],
                policy=dict(version="current", mode="strict"),
            ),
        )
        == expected
    )


def test_packaged_omarchy_integrity_after_requests():
    assert (
        integrity()
        == "66a557b3da49ec1720c217b6b7b8b20ee6ea3b66748dc0731fb78cad04d6449f"
    )
