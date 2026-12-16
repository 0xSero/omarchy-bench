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


import base64, hashlib, io, tarfile, zipfile


def digest(fs):
    h = hashlib.sha256()
    for k, v in sorted(fs.items()):
        b = k.encode()
        h.update(len(b).to_bytes(4, "big") + b + len(v).to_bytes(8, "big") + v)
    return h.hexdigest()


def test_equivalent_representations_and_rollback(tmp_path):
    fs = {"plugin.json": b'{"id":"fan"}', "src/- ctl\n☀": bytes(range(128))}
    src = tmp_path / "export"
    src.mkdir()
    for k, v in fs.items():
        p = src / k
        p.parent.mkdir(exist_ok=True)
        p.write_bytes(v)
    sources = [src]
    for i in range(2):
        p = tmp_path / f"{i}.zip"
        sources.append(p)
        with zipfile.ZipFile(
            p, "w", compression=[zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED][i]
        ) as z:
            for k in list(fs) if i else reversed(fs):
                z.writestr(k, fs[k])
    p = tmp_path / "tree.tgz"
    sources.append(p)
    with tarfile.open(p, "w:gz") as t:
        for k, v in fs.items():
            entry = tarfile.TarInfo(k)
            entry.size = len(v)
            entry.mtime = 1234
            t.addfile(entry, io.BytesIO(v))
    q = dict(op="install", id="fan", expected=digest(fs))
    for p in sources:
        assert call(tmp_path, q | dict(source=str(p))) == dict(
            id="fan", count=2, digest=digest(fs)
        )
    (src / "new").write_bytes(b"new")
    call(
        tmp_path,
        q
        | dict(
            source=str(src), expected=digest(fs | {"new": b"new"}), fault="after-clear"
        ),
        ok=False,
    )
    assert call(tmp_path, dict(op="read", id="fan")) == {
        k: base64.b64encode(v).decode() for k, v in fs.items()
    }


@pytest.mark.parametrize(
    "bad",
    [
        "../other",
        "/absolute",
        ".git/metadata",
        "dir/./file",
        "dir//file",
        "zip-link",
        "a-conflict",
    ],
)
def test_rejected_entries(tmp_path, bad):
    fs = {"plugin.json": b'{"id":"fan"}'}
    p = tmp_path / "bad.zip"
    with zipfile.ZipFile(p, "w") as z:
        z.writestr("plugin.json", fs["plugin.json"])
        if bad == "zip-link":
            link = zipfile.ZipInfo(bad)
            link.external_attr = 0o120777 << 16
            z.writestr(link, b"")
            fs[bad] = b""
        elif bad == "a-conflict":
            for k in ["a/file", "a"]:
                z.writestr(k, b"")
                fs[k] = b""
        else:
            z.writestr(bad, b"")
            fs[bad] = b""
    call(
        tmp_path,
        dict(op="install", id="fan", source=str(p), expected=digest(fs)),
        ok=False,
    )
    assert call(tmp_path, dict(op="read", id="fan")) == {}


def test_reserved_namespace(tmp_path):
    src = tmp_path / "candidate"
    src.mkdir()
    fs = {"plugin.json": b'{"id":"omarchy.core"}'}
    (src / "plugin.json").write_bytes(fs["plugin.json"])
    call(
        tmp_path,
        dict(op="install", id="omarchy.core", source=str(src), expected=digest(fs)),
        ok=False,
    )


def test_git_checkout_is_pinned(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()

    def git(*args):
        return subprocess.check_output(["git", "-C", repo, *args], text=True).strip()

    git("init", "-q")
    fs = {"plugin.json": b'{"id":"gitview"}', "view": b"original"}
    for k, v in fs.items():
        (repo / k).write_bytes(v)
    git("add", ".")
    git(
        "-c",
        "user.name=Test",
        "-c",
        "user.email=test@example.invalid",
        "commit",
        "-qm",
        "fixture",
    )
    commit = git("rev-parse", "HEAD")
    (repo / "view").write_text("tracked update")
    git("add", "view")
    git(
        "-c",
        "user.name=Test",
        "-c",
        "user.email=test@example.invalid",
        "commit",
        "-qm",
        "later version",
    )
    (repo / "view").write_text("mutable")
    q = dict(
        op="install", id="gitview", source=str(repo), expected=digest(fs), commit=commit
    )
    assert call(tmp_path, q)["digest"] == digest(fs)
    call(tmp_path, q | {"commit": "HEAD"}, ok=False)
    assert (
        call(tmp_path, dict(op="read", id="gitview"))["view"]
        == base64.b64encode(b"original").decode()
    )


def test_archive_order_and_timestamp_permutations(tmp_path):
    rng = random.Random(7117)
    fs = {"plugin.json": b'{"id":"view"}'}
    for i in range(19):
        name = rng.choice(["dir/", "empty/", "src/"]) + "-α " + str(i)
        fs[name] = rng.randbytes(i % 7)
    names = list(fs)
    for k in range(4):
        rng.shuffle(names)
        p = tmp_path / f"export-{k}.zip"
        with zipfile.ZipFile(p, "w") as archive:
            for name in names:
                info = zipfile.ZipInfo(name, date_time=(2001 + k, 2, 1, 1, 1, 2))
                info.compress_type = rng.choice(
                    [zipfile.ZIP_DEFLATED, zipfile.ZIP_STORED]
                )
                archive.writestr(info, fs[name])
        got = call(
            tmp_path, dict(op="install", id="view", expected=digest(fs), source=str(p))
        )
        assert got["count"] == len(fs) and got["digest"] == digest(fs)


def test_packaged_omarchy_integrity_after_requests():
    assert (
        integrity()
        == "66a557b3da49ec1720c217b6b7b8b20ee6ea3b66748dc0731fb78cad04d6449f"
    )
