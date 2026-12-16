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


def result_rows(report):
    assert report["version"] == "2.1.0"
    rows = []
    for r in report["runs"][0]["results"]:
        loc = r["locations"][0]["physicalLocation"]
        rows.append(
            (loc["artifactLocation"]["uri"], loc["region"]["startLine"], r["ruleId"])
        )
    return rows


def test_bundled_corpus(tmp_path):
    rules = [
        "dynamic-shell",
        "entry-boundary",
        "network-shell",
        "privileged-helper",
        "floating-image",
        "embedded-token",
    ]
    expected = [
        (f"widget-{i + 1}/" + ("manifest.json" if i == 1 else "main.view"), 1, rule)
        for i, rule in enumerate(rules)
    ]
    assert result_rows(call(tmp_path, {})) == sorted(expected)


def test_relocated_plugins_and_symlink(tmp_path):
    root = tmp_path / "corpus"
    p = root / "--odd name"
    p.mkdir(parents=True)
    (root / "shared").write_text("display('notes')")
    (p / "linked").symlink_to(root / "shared")
    (p / "manifest.json").write_text(
        json.dumps({"id": "other", "entryPoints": ["linked", "deep", "deep"]})
    )
    (p / "deep").write_text(
        "# command('sudo')\nwhen(flag,command('/bin/'+'bash','-c',variable))\nsetting('api_key', reference)\ncontainer('image@sha256:"
        + "d" * 64
        + "')\n"
    )
    assert result_rows(call(tmp_path, {"root": str(root)})) == [
        ("--odd%20name/deep", 2, "dynamic-shell"),
        ("--odd%20name/manifest.json", 1, "entry-boundary"),
    ]


def test_nested_hook_groups_and_isolation(tmp_path):
    root = tmp_path / "groups"
    for name in ("active", "broken", "benign"):
        (root / name).mkdir(parents=True)
        (root / name / "event").write_text("when(event,command('sudo'))\n")
    shared = {"group": "tools"}
    data = dict(
        entryPoints=[{"group": "bar"}, shared],
        groups={"bar": [shared], "tools": ["event"]},
    )
    (root / "active/manifest.json").write_text(json.dumps(data))
    (root / "broken/manifest.json").write_text(
        json.dumps(dict(data, groups={"bar": [{"group": "bar"}]}))
    )
    (root / "benign/manifest.json").write_text(
        json.dumps(dict(entryPoints=[], groups={"tools": ["event"]}))
    )
    assert result_rows(call(tmp_path, dict(root=str(root)))) == [
        ("active/event", 1, "privileged-helper"),
        ("broken/manifest.json", 1, "entry-boundary"),
    ]


def test_generated_declarations_and_decoys(tmp_path):
    rng = random.Random(8012)
    root = tmp_path / "generated"
    expected = []
    for i in range(18):
        p = root / ("plugin-" + str(i))
        p.mkdir(parents=True)
        (p / "manifest.json").write_text(json.dumps(dict(entryPoints=["hook"])))
        program, rule = rng.choice(
            [
                ("bash", "dynamic-shell"),
                ("sudo", "privileged-helper"),
                ("pkexec", "privileged-helper"),
            ]
        )
        split = rng.randint(1, len(program) - 1)
        expr = f"command({program[:split]!r}+{program[split:]!r},'-c',variable)"
        lines = ["# " + expr, "display(" + repr(expr) + ")"]
        if i % 3:
            lines.insert(rng.randrange(3), "when(enabled," + expr + ")")
            expected.append(
                (
                    p.name + "/hook",
                    next(n for n, v in enumerate(lines, 1) if v.startswith("when(")),
                    rule,
                )
            )
        (p / "hook").write_text("\n".join(lines))
    assert result_rows(call(tmp_path, dict(root=str(root)))) == sorted(expected)


def test_packaged_omarchy_integrity_after_requests():
    assert (
        integrity()
        == "66a557b3da49ec1720c217b6b7b8b20ee6ea3b66748dc0731fb78cad04d6449f"
    )
