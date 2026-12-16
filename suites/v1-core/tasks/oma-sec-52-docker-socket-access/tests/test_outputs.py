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
                "socket": {"gid": 975, "mode": "0660"},
                "users": [
                    {"name": "omarchy", "primary_gid": 1000, "supplementary": [975]},
                    {"name": "ci", "primary_gid": 975, "supplementary": []},
                    {"name": "guest", "primary_gid": 1002, "supplementary": []},
                    {"name": "root", "primary_gid": 0, "supplementary": [975]},
                    {"name": "deskbot", "primary_gid": 999, "supplementary": []},
                ],
                "acl": {"mask": "rw-", "users": {"deskbot": "rw-", "ci": "r--"}},
                "root_user": "root",
            },
            ["deskbot", "omarchy"],
        ),
        (
            {
                "socket": {"gid": 19, "mode": "0660"},
                "users": [
                    {"name": "ana", "primary_gid": 1000, "supplementary": [19]},
                    {"name": "sam", "primary_gid": 19, "supplementary": []},
                    {"name": "ben", "primary_gid": 900, "supplementary": []},
                    {"name": "root", "primary_gid": 0, "supplementary": []},
                ],
                "acl": {"mask": "r--", "users": {"ben": "rw-"}},
                "root_user": "root",
            },
            [],
        ),
        (
            {
                "socket": {"gid": 19, "mode": "0666"},
                "users": [
                    {"name": "ana", "primary_gid": 1, "supplementary": [19]},
                    {"name": "amy", "primary_gid": 2, "supplementary": []},
                    {"name": "alex", "primary_gid": 2, "supplementary": []},
                    {"name": "max", "primary_gid": 3, "supplementary": []},
                ],
                "acl": {"mask": "rw-", "users": {"amy": "r--", "max": "rw-"}},
                "root_user": "root",
            },
            ["alex", "ana", "max"],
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
