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
                "processes": [
                    {"pid": 82, "exe": "/usr/bin/desk (deleted)", "start": 100},
                    {"pid": 10, "exe": "/opt/local (deleted)", "start": 101},
                    {"pid": 11, "exe": "/usr/bin/desk", "start": 120},
                    {"pid": 12, "exe": "/usr/bin/desk (deleted)", "start": 119},
                ],
                "owners": {"/usr/bin/desk": "desk-shell"},
                "upgrades": [
                    {"package": "desk-shell", "time": 119},
                    {"package": "other", "time": 132},
                ],
            },
            [
                {
                    "pid": 10,
                    "path": "/opt/local",
                    "owner": None,
                    "action": "investigate",
                },
                {
                    "pid": 12,
                    "path": "/usr/bin/desk",
                    "owner": "desk-shell",
                    "action": "investigate",
                },
                {
                    "pid": 82,
                    "path": "/usr/bin/desk",
                    "owner": "desk-shell",
                    "action": "restart-candidate",
                },
            ],
        ),
        (
            {
                "processes": [
                    {"pid": 9, "exe": "/opt/odd (deleted)/bin (deleted)", "start": 40},
                    {"pid": 19, "exe": "/usr/bin/other", "start": 20},
                ],
                "owners": {"/opt/odd (deleted)/bin": "addon"},
                "upgrades": [
                    {"package": "addon", "time": 39},
                    {"package": "addon", "time": 42},
                ],
            },
            [
                {
                    "pid": 9,
                    "path": "/opt/odd (deleted)/bin",
                    "owner": "addon",
                    "action": "restart-candidate",
                }
            ],
        ),
        (
            {
                "processes": [],
                "owners": {"/usr/bin/desk": "desk-shell"},
                "upgrades": [
                    {"package": "desk-shell", "time": 119},
                    {"package": "other", "time": 132},
                ],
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
