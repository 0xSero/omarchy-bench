import json
import subprocess
from pathlib import Path

ROOT = Path("/home/omarchy/casework")


def test_vendor_tree_intact():
    cmd = "LC_ALL=C tar --sort=name --numeric-owner -cf - -C /usr/share omarchy | sha256sum"
    digest = subprocess.check_output(
        ["/bin/bash", "-o", "pipefail", "-c", cmd], text=True
    )
    assert digest == Path("/opt/fixture-integrity/vendor.sha256").read_text()


def test_evidence_and_variants(tmp_path):
    captures = [
        (
            {
                "packages": [
                    {"name": "desk", "reason": "explicit", "depends": ["ui"]},
                    {"name": "ui", "reason": "dependency", "depends": ["common"]},
                    {"name": "common", "reason": "dependency", "depends": []},
                    {"name": "legacy-font", "reason": "dependency", "depends": []},
                    {"name": "cycle-a", "reason": "dependency", "depends": ["cycle-b"]},
                    {"name": "cycle-b", "reason": "dependency", "depends": ["cycle-a"]},
                    {
                        "name": "operator-tool",
                        "reason": "dependency",
                        "depends": ["codec"],
                    },
                    {"name": "codec", "reason": "dependency", "depends": []},
                ],
                "keep": ["operator-tool"],
            },
            ["cycle-a", "cycle-b", "legacy-font"],
        ),
        (
            {
                "packages": [
                    {"name": "one", "reason": "explicit", "depends": ["a"]},
                    {"name": "a", "reason": "dependency", "depends": ["b"]},
                    {"name": "b", "reason": "dependency", "depends": ["a"]},
                    {"name": "c", "reason": "dependency", "depends": ["one"]},
                    {"name": "standalone", "reason": "dependency", "depends": []},
                ],
                "keep": [],
            },
            ["c", "standalone"],
        ),
        (
            {
                "packages": [
                    {"name": "one", "reason": "explicit", "depends": ["a"]},
                    {"name": "a", "reason": "dependency", "depends": ["b"]},
                    {"name": "b", "reason": "dependency", "depends": ["a"]},
                    {"name": "c", "reason": "dependency", "depends": ["one"]},
                    {"name": "standalone", "reason": "dependency", "depends": []},
                ],
                "keep": ["c", "standalone"],
            },
            [],
        ),
    ]
    for i, (snapshot, expected) in enumerate(captures):
        path = ROOT / "evidence.json" if i == 0 else tmp_path / f"capture-{i}.json"
        if i:
            path.write_text(json.dumps(snapshot))
        before = path.read_bytes()
        assert json.loads(before) == snapshot
        result = subprocess.run(
            [ROOT / "bin/audit", path], capture_output=True, check=True
        )
        assert json.loads(result.stdout) == expected
        assert path.read_bytes() == before
