import json
import os
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path("/home/omarchy/casework")


def test_vendor_tree_intact():
    cmd = "LC_ALL=C tar --sort=name --numeric-owner -cf - -C /usr/share omarchy | sha256sum"
    digest = subprocess.check_output(
        ["/bin/bash", "-o", "pipefail", "-c", cmd], text=True
    )
    assert digest == Path("/opt/fixture-integrity/vendor.sha256").read_text()


def test_text_roundtrip(tmp_path):
    for title, message in [
        ("A & B", "<i>no style</i>"),
        ("&lt; $() ;", "-x\n<file/>"),
        ("", ""),
    ]:
        sent = json.loads(
            subprocess.check_output([ROOT / "bin/toast", title, message], cwd=tmp_path)
        )
        assert sent[:2] == ["notify", "--"] and len(sent) == 3
        doc = ET.fromstring("<root>" + sent[2] + "</root>")
        assert (
            len(doc) == 1
            and doc[0].tag == "b"
            and not doc[0].attrib
            and len(doc[0]) == 0
        )
        assert (
            not doc.text
            and (doc[0].text or "") == title
            and doc[0].tail == "\n" + message
        )


def test_wrong_count():
    for args in [[], ["one"], ["a", "b", "c"]]:
        p = subprocess.run([ROOT / "bin/toast", *args], capture_output=True)
        assert p.returncode and not p.stdout


def test_bridge_invoked_once_and_preserved(tmp_path):
    bridge = ROOT / "libexec/desktop-bus"
    assert (
        bridge.read_bytes()
        == b'#!/usr/bin/python3\nimport json\nimport os\nimport sys\n\nmessage = json.dumps(sys.argv[1:], ensure_ascii=False)\nif "DESKTOP_TRACE" in os.environ:\n    with open(os.environ["DESKTOP_TRACE"], "a", encoding="utf-8") as trace:\n        print(message, file=trace)\nprint(message)\n'
    )
    assert os.access(bridge, os.X_OK)
    trace = tmp_path / "desktop.jsonl"
    env = dict(os.environ, DESKTOP_TRACE=str(trace))
    command = ROOT / "bin/toast"
    result = subprocess.run(
        [command, *["text", "details"]],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        check=True,
    )
    records = [json.loads(line) for line in trace.read_text().splitlines()]
    assert records == [json.loads(result.stdout)]
    rejected = subprocess.run(
        [command, *["title only"]], cwd=tmp_path, env=env, capture_output=True
    )
    assert rejected.returncode != 0
    assert [json.loads(line) for line in trace.read_text().splitlines()] == records
