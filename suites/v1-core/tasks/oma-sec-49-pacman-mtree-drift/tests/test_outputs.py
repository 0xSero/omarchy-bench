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
                "mtree": [
                    {
                        "path": "etc/desk.conf",
                        "sha256": "1111111111111111111111111111111111111111111111111111111111111111",
                        "backup": True,
                    },
                    {
                        "path": "usr/bin/desk",
                        "sha256": "1111111111111111111111111111111111111111111111111111111111111111",
                        "backup": False,
                    },
                    {
                        "path": "usr/share/manual",
                        "sha256": "1111111111111111111111111111111111111111111111111111111111111111",
                        "backup": False,
                    },
                    {
                        "path": "etc/absent.conf",
                        "sha256": "2222222222222222222222222222222222222222222222222222222222222222",
                        "backup": True,
                    },
                ],
                "observed": {
                    "etc/desk.conf": "2222222222222222222222222222222222222222222222222222222222222222",
                    "usr/bin/desk": "2222222222222222222222222222222222222222222222222222222222222222",
                    "usr/share/manual": "1111111111111111111111111111111111111111111111111111111111111111",
                    "var/cache/local": "1111111111111111111111111111111111111111111111111111111111111111",
                },
            },
            {
                "missing": ["etc/absent.conf"],
                "modified_config": ["etc/desk.conf"],
                "modified_payload": ["usr/bin/desk"],
                "unmanaged": ["var/cache/local"],
            },
        ),
        (
            {
                "mtree": [
                    {
                        "path": "usr/bin/worker",
                        "sha256": "2222222222222222222222222222222222222222222222222222222222222222",
                        "backup": False,
                    },
                    {
                        "path": "etc/ok",
                        "sha256": "2222222222222222222222222222222222222222222222222222222222222222",
                        "backup": True,
                    },
                ],
                "observed": {
                    "etc/ok": "2222222222222222222222222222222222222222222222222222222222222222",
                    "etc/extra": "1111111111111111111111111111111111111111111111111111111111111111",
                },
            },
            {
                "missing": ["usr/bin/worker"],
                "modified_config": [],
                "modified_payload": [],
                "unmanaged": ["etc/extra"],
            },
        ),
        (
            {"mtree": [], "observed": {}},
            {
                "missing": [],
                "modified_config": [],
                "modified_payload": [],
                "unmanaged": [],
            },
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
