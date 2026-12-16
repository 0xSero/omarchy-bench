import json
import os
import subprocess
from pathlib import Path

ROOT = Path("/home/omarchy/casework")


def test_vendor_tree_intact():
    cmd = "LC_ALL=C tar --sort=name --numeric-owner -cf - -C /usr/share omarchy | sha256sum"
    digest = subprocess.check_output(
        ["/bin/bash", "-o", "pipefail", "-c", cmd], text=True
    )
    assert digest == Path("/opt/fixture-integrity/vendor.sha256").read_text()


def test_origin_and_literal_delivery():
    good = [
        "HTTPS://SUPPORT.OMARCHY.TEST/a?q=$();x#frag",
        "https://support.omarchy.test:443/",
        "https://support.omarchy.test",
    ]
    bad = [
        "https://support.omarchy.test.evil.test/",
        "http://support.omarchy.test",
        "/local",
        "https://a@support.omarchy.test",
        "https://support.omarchy.test:",
        "https://support.omarchy.test:444",
        "https://support.omarchy.test/a\\b",
        " https://support.omarchy.test",
        "https://support.omarchy.test/a\tb",
        "https://support.omarchy.test/\x7f",
        "https://support.omarchy.test:abc",
    ]
    for url in good + bad:
        p = subprocess.run([ROOT / "bin/open-help", url], capture_output=True)
        if url in good:
            assert p.returncode == 0 and json.loads(p.stdout) == ["open", "--", url]
        else:
            assert p.returncode != 0 and not p.stdout


def test_arity():
    for args in [[], ["https://support.omarchy.test", "extra"]]:
        p = subprocess.run([ROOT / "bin/open-help", *args], capture_output=True)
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
    command = ROOT / "bin/open-help"
    result = subprocess.run(
        [command, *["https://support.omarchy.test/desk"]],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        check=True,
    )
    records = [json.loads(line) for line in trace.read_text().splitlines()]
    assert records == [json.loads(result.stdout)]
    rejected = subprocess.run(
        [command, *["https://other.invalid"]],
        cwd=tmp_path,
        env=env,
        capture_output=True,
    )
    assert rejected.returncode != 0
    assert [json.loads(line) for line in trace.read_text().splitlines()] == records
