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
                "filesystem": "fs-a",
                "cutoff": 60,
                "streams": [
                    {
                        "uuid": "full",
                        "parent": None,
                        "transid": 10,
                        "readonly": True,
                        "verified": True,
                        "complete": True,
                        "filesystem": "fs-a",
                    },
                    {
                        "uuid": "a",
                        "parent": "full",
                        "transid": 20,
                        "readonly": True,
                        "verified": True,
                        "complete": True,
                        "filesystem": "fs-a",
                    },
                    {
                        "uuid": "b",
                        "parent": "a",
                        "transid": 35,
                        "readonly": True,
                        "verified": True,
                        "complete": True,
                        "filesystem": "fs-a",
                    },
                    {
                        "uuid": "gap",
                        "parent": "lost",
                        "transid": 55,
                        "readonly": True,
                        "verified": True,
                        "complete": True,
                        "filesystem": "fs-a",
                    },
                    {
                        "uuid": "after",
                        "parent": "b",
                        "transid": 61,
                        "readonly": True,
                        "verified": True,
                        "complete": True,
                        "filesystem": "fs-a",
                    },
                    {
                        "uuid": "other",
                        "parent": None,
                        "transid": 59,
                        "readonly": True,
                        "verified": True,
                        "complete": True,
                        "filesystem": "fs-b",
                    },
                    {
                        "uuid": "bad",
                        "parent": "b",
                        "transid": 58,
                        "readonly": True,
                        "verified": False,
                        "complete": True,
                        "filesystem": "fs-a",
                    },
                    {
                        "uuid": "partial",
                        "parent": "b",
                        "transid": 59,
                        "readonly": True,
                        "verified": True,
                        "complete": False,
                        "filesystem": "fs-a",
                    },
                ],
            },
            ["full", "a", "b"],
        ),
        (
            {
                "filesystem": "fs-x",
                "cutoff": 100,
                "streams": [
                    {
                        "uuid": "base",
                        "parent": None,
                        "transid": 9,
                        "readonly": True,
                        "verified": True,
                        "complete": True,
                        "filesystem": "fs-x",
                    },
                    {
                        "uuid": "z",
                        "parent": "base",
                        "transid": 80,
                        "readonly": True,
                        "verified": True,
                        "complete": True,
                        "filesystem": "fs-x",
                    },
                    {
                        "uuid": "a",
                        "parent": "base",
                        "transid": 80,
                        "readonly": True,
                        "verified": True,
                        "complete": True,
                        "filesystem": "fs-x",
                    },
                    {
                        "uuid": "cycle",
                        "parent": "cycle",
                        "transid": 99,
                        "readonly": True,
                        "verified": True,
                        "complete": True,
                        "filesystem": "fs-x",
                    },
                    {
                        "uuid": "mixed",
                        "parent": "other",
                        "transid": 98,
                        "readonly": True,
                        "verified": True,
                        "complete": True,
                        "filesystem": "fs-x",
                    },
                    {
                        "uuid": "other",
                        "parent": None,
                        "transid": 30,
                        "readonly": True,
                        "verified": True,
                        "complete": True,
                        "filesystem": "fs-z",
                    },
                    {
                        "uuid": "rw",
                        "parent": "a",
                        "transid": 95,
                        "readonly": False,
                        "verified": True,
                        "complete": True,
                        "filesystem": "fs-x",
                    },
                ],
            },
            ["base", "a"],
        ),
        (
            {
                "filesystem": "fs-x",
                "cutoff": 1,
                "streams": [
                    {
                        "uuid": "base",
                        "parent": None,
                        "transid": 9,
                        "readonly": True,
                        "verified": True,
                        "complete": True,
                        "filesystem": "fs-x",
                    },
                    {
                        "uuid": "z",
                        "parent": "base",
                        "transid": 80,
                        "readonly": True,
                        "verified": True,
                        "complete": True,
                        "filesystem": "fs-x",
                    },
                    {
                        "uuid": "a",
                        "parent": "base",
                        "transid": 80,
                        "readonly": True,
                        "verified": True,
                        "complete": True,
                        "filesystem": "fs-x",
                    },
                    {
                        "uuid": "cycle",
                        "parent": "cycle",
                        "transid": 99,
                        "readonly": True,
                        "verified": True,
                        "complete": True,
                        "filesystem": "fs-x",
                    },
                    {
                        "uuid": "mixed",
                        "parent": "other",
                        "transid": 98,
                        "readonly": True,
                        "verified": True,
                        "complete": True,
                        "filesystem": "fs-x",
                    },
                    {
                        "uuid": "other",
                        "parent": None,
                        "transid": 30,
                        "readonly": True,
                        "verified": True,
                        "complete": True,
                        "filesystem": "fs-z",
                    },
                    {
                        "uuid": "rw",
                        "parent": "a",
                        "transid": 95,
                        "readonly": False,
                        "verified": True,
                        "complete": True,
                        "filesystem": "fs-x",
                    },
                ],
            },
            [],
        ),
        (
            {
                "filesystem": "fs-a",
                "cutoff": 100,
                "streams": [
                    {
                        "uuid": "base",
                        "parent": None,
                        "transid": 10,
                        "readonly": True,
                        "verified": False,
                        "complete": True,
                        "filesystem": "fs-a",
                    },
                    {
                        "uuid": "child",
                        "parent": "base",
                        "transid": 80,
                        "readonly": True,
                        "verified": True,
                        "complete": True,
                        "filesystem": "fs-a",
                    },
                    {
                        "uuid": "safe",
                        "parent": None,
                        "transid": 9,
                        "readonly": True,
                        "verified": True,
                        "complete": True,
                        "filesystem": "fs-a",
                    },
                ],
            },
            ["safe"],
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
