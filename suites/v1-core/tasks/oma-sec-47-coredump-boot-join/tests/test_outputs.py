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
                "unit": "desk-shell.service",
                "cores": [
                    {
                        "_BOOT_ID": "ac",
                        "COREDUMP_PID": "42",
                        "COREDUMP_USER_UNIT": "desk-shell.service",
                        "COREDUMP_EXE": "/usr/bin/desk",
                        "COREDUMP_SIGNAL_NAME": "SIGABRT",
                    },
                    {
                        "_BOOT_ID": "ab",
                        "COREDUMP_PID": "42",
                        "COREDUMP_USER_UNIT": "desk-shell.service",
                        "COREDUMP_EXE": "/usr/bin/desk",
                        "COREDUMP_SIGNAL_NAME": "SIGSEGV",
                    },
                    {
                        "_BOOT_ID": "ac",
                        "COREDUMP_PID": "72",
                        "COREDUMP_USER_UNIT": "other.service",
                        "COREDUMP_EXE": "/usr/bin/other",
                        "COREDUMP_SIGNAL_NAME": "SIGABRT",
                    },
                ],
                "journal": [
                    {
                        "_BOOT_ID": "ab",
                        "_PID": "42",
                        "__REALTIME_TIMESTAMP": "9",
                        "MESSAGE": "layout lost",
                    },
                    {
                        "_BOOT_ID": "ac",
                        "_PID": "11",
                        "__REALTIME_TIMESTAMP": "99",
                        "MESSAGE": "unrelated",
                    },
                    {
                        "_BOOT_ID": "ab",
                        "_PID": "42",
                        "__REALTIME_TIMESTAMP": "19",
                        "MESSAGE": "renderer quit",
                    },
                    {
                        "_BOOT_ID": "ac",
                        "_PID": "42",
                        "__REALTIME_TIMESTAMP": "20",
                        "MESSAGE": "profile mismatch",
                    },
                    {
                        "_BOOT_ID": "ad",
                        "_PID": "42",
                        "__REALTIME_TIMESTAMP": "66",
                        "MESSAGE": "old boot",
                    },
                ],
            },
            [
                {
                    "boot": "ab",
                    "pid": 42,
                    "exe": "/usr/bin/desk",
                    "signal": "SIGSEGV",
                    "last_message": "renderer quit",
                },
                {
                    "boot": "ac",
                    "pid": 42,
                    "exe": "/usr/bin/desk",
                    "signal": "SIGABRT",
                    "last_message": "profile mismatch",
                },
            ],
        ),
        (
            {
                "unit": "sync.service",
                "cores": [
                    {
                        "_BOOT_ID": "bf",
                        "COREDUMP_PID": "819",
                        "COREDUMP_USER_UNIT": "sync.service",
                        "COREDUMP_EXE": "/opt/sync",
                        "COREDUMP_SIGNAL_NAME": "SIGBUS",
                    }
                ],
                "journal": [
                    {
                        "_BOOT_ID": "bd",
                        "_PID": "819",
                        "__REALTIME_TIMESTAMP": "91",
                        "MESSAGE": "different boot",
                    }
                ],
            },
            [
                {
                    "boot": "bf",
                    "pid": 819,
                    "exe": "/opt/sync",
                    "signal": "SIGBUS",
                    "last_message": None,
                }
            ],
        ),
        (
            {
                "unit": "none",
                "cores": [
                    {
                        "_BOOT_ID": "bf",
                        "COREDUMP_PID": "819",
                        "COREDUMP_USER_UNIT": "sync.service",
                        "COREDUMP_EXE": "/opt/sync",
                        "COREDUMP_SIGNAL_NAME": "SIGBUS",
                    }
                ],
                "journal": [
                    {
                        "_BOOT_ID": "bd",
                        "_PID": "819",
                        "__REALTIME_TIMESTAMP": "91",
                        "MESSAGE": "different boot",
                    }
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
