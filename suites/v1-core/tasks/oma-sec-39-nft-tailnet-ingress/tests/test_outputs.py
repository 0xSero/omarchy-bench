import re
import shlex
import subprocess
from pathlib import Path

ROOT = Path("/home/omarchy/casework")


def test_vendor_tree_intact():
    cmd = "LC_ALL=C tar --sort=name --numeric-owner -cf - -C /usr/share omarchy | sha256sum"
    digest = subprocess.check_output(
        ["/bin/bash", "-o", "pipefail", "-c", cmd], text=True
    )
    assert digest == Path("/opt/fixture-integrity/vendor.sha256").read_text()


def test_input_chain_shape_and_conditions():
    lines = [
        x.split("#", 1)[0].strip()
        for x in (ROOT / "rules/desk.nft").read_text().splitlines()
    ]
    tokens = [shlex.split(x) for x in lines if x]
    assert tokens[:2] == [["table", "inet", "desk", "{"], ["chain", "input", "{"]]
    assert tokens[-2:] == [["}"], ["}"]]
    body = [" ".join(x).rstrip(";") for x in tokens[2:-2]]
    rules = []
    directives = []
    for row in body:
        for stmt in (x.strip() for x in row.split(";") if x.strip()):
            if stmt.startswith(("type ", "policy ")):
                directives.append(stmt)
            else:
                rules.append(stmt)
    assert sorted(directives) == sorted(
        ["type filter hook input priority 0", "policy drop"]
    )
    assert "iifname lo accept" in rules
    assert any(
        r
        in (
            "iifname tailscale0 tcp dport 22 accept",
            "tcp dport 22 iifname tailscale0 accept",
        )
        for r in rules
    )
    assert any(
        re.fullmatch(
            r"ct state (established,\s*related|related,\s*established) accept", r
        )
        for r in rules
    )
    assert len(rules) == 3

    # nft parses the file before querying netlink. The benchmark has no NET_ADMIN.
    check = subprocess.run(
        ["nft", "--check", "-f", ROOT / "rules/desk.nft"],
        text=True,
        capture_output=True,
        env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"},
    )
    if check.returncode:
        denied = {
            "netlink: Error: cache initialization failed: Operation not permitted",
            "Error: Operation not permitted (perhaps you must be root?)",
        }
        diagnostics = set(check.stderr.strip().splitlines())
        assert diagnostics and diagnostics <= denied, check.stderr
