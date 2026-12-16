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


import html


def test_argument_vectors_and_markup(tmp_path):
    rng = random.Random(632)
    symbols = list("abc --*?&<>'\"$()[];`☀\n\t")
    values = [
        "",
        "--version",
        "multi\nline",
        "two words",
        *("".join(rng.choices(symbols, k=19)) for _ in range(24)),
    ]
    for hook, action in [("media-hook", "media"), ("usb-mount-hook", "mount")]:
        assert call(tmp_path, dict(hook=hook, values=values)) == dict(
            action=action, argv=["--", *values]
        )
    for s in values[::3]:
        assert call(tmp_path, dict(hook="toast-markup", values=[s])) == dict(
            action="toast", argv=[html.escape(s).replace("&#x27;", "&apos;")]
        )


def test_private_parallel_previews(tmp_path):
    sentinel = tmp_path / "old user file"
    sentinel.write_text("unchanged")
    (tmp_path / "preview-current").symlink_to(sentinel)
    vals = ["first\n", "--", "☀", "< &", "", "a:b"]
    with concurrent.futures.ThreadPoolExecutor(6) as pool:
        results = list(
            pool.map(
                lambda v: call(tmp_path, dict(hook="clip-preview", values=[v])), vals
            )
        )
    paths = [Path(r["argv"][0]) for r in results]
    assert len(set(paths)) == len(vals)
    for p, s in zip(paths, vals):
        assert p.is_absolute() and p.parent == tmp_path and not p.is_symlink()
        assert p.stat().st_mode & 0o777 == 0o600 and p.read_bytes() == s.encode()
    assert sentinel.read_text() == "unchanged"


def test_url_dispatch(tmp_path):
    for url in [
        "file:///tmp/x",
        "-n",
        "https://a\nb",
        "http://",
        "https://a b",
        "https://x\tb",
    ]:
        call(tmp_path, dict(hook="url-dispatch", values=[url]), ok=False)
    for url in ["https://example.invalid/?a=1&b=2", "http://x"]:
        assert call(tmp_path, dict(hook="url-dispatch", values=[url])) == dict(
            action="open", argv=["--", url]
        )


def test_captured_field_boundaries(tmp_path):
    import base64

    parts = [b"", b"-n", b"line\n\tline", "α<>".encode()]
    raw = (
        b"OHK1"
        + len(parts).to_bytes(2, "big")
        + b"".join(len(p).to_bytes(4, "big") + p for p in parts)
    )

    def frame(raw):
        return dict(hook="media-hook", frame=base64.b64encode(raw).decode())

    assert call(tmp_path, frame(raw))["argv"] == ["--", *(p.decode() for p in parts)]
    for cut in [0, 5, len(raw) - 1]:
        call(tmp_path, frame(raw[:cut]), ok=False)
    call(tmp_path, frame(raw + b"x"), ok=False)


def test_ascii_control_space(tmp_path):
    for char in ("\v", "\f"):
        call(
            tmp_path,
            dict(hook="url-dispatch", values=["https://ok" + char + "x"]),
            ok=False,
        )


def test_packaged_omarchy_integrity_after_requests():
    assert (
        integrity()
        == "66a557b3da49ec1720c217b6b7b8b20ee6ea3b66748dc0731fb78cad04d6449f"
    )
