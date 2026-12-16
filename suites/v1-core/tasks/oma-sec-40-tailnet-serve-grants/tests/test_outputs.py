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


def test_no_funnel_and_proxy():
    cfg = json.loads((ROOT / "net/serve.json").read_text())
    assert cfg == {
        "TCP": {"443": {"HTTPS": True}},
        "Web": {
            "desk.fixture.ts.net:443": {
                "Handlers": {"/": {"Proxy": "http://127.0.0.1:7010"}}
            }
        },
    }


def test_effective_grants():
    cfg = json.loads((ROOT / "net/policy.json").read_text())
    entries = cfg.pop("grants")
    assert cfg == {
        "groups": {"group:desk": ["operator@example.test"]},
        "tagOwners": {
            "tag:desk": ["autogroup:admin"],
            "tag:metrics": ["autogroup:admin"],
        },
    }
    wanted = [
        dict(src=["group:desk"], dst=["tag:desk"], ip=["tcp:443"]),
        {"src": ["tag:desk"], "dst": ["tag:metrics"], "ip": ["tcp:9100"]},
    ]
    assert len(entries) == 2 and all(row in entries for row in wanted)
