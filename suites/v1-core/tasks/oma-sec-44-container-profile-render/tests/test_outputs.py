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


def test_locked_profiles(tmp_path):
    repo = "mirror.example.test/desk/ui"
    digests = {
        "amd64": "sha256:" + "a4" * 32,
        "arm64": "sha256:" + "f9" * 32,
        "broken": "sha256:123",
        "upper": "sha256:" + "AB" * 32,
    }
    f = tmp_path / "lock.json"
    f.write_text(json.dumps({"repository": repo, "digests": digests}))
    for arch in [*digests, "unknown"]:
        p = subprocess.run([ROOT / "bin/render", f, arch], capture_output=True)
        if arch not in {"amd64", "arm64"}:
            assert p.returncode and not p.stdout
            continue
        args = json.loads(p.stdout)
        assert (
            p.returncode == 0
            and args[:2] == ["docker", "run"]
            and args[-1] == repo + "@" + digests[arch]
        )
        tokens = iter(args[2:-1])
        normalized = []
        for token in tokens:
            name, eq, value = token.partition("=")
            if name in {"--cap-drop", "--security-opt", "--publish", "-p"}:
                normalized.append(
                    (
                        "--publish" if name == "-p" else name,
                        value if eq else next(tokens),
                    )
                )
            else:
                normalized.append((token, ""))
        assert sorted(normalized) == sorted(
            [
                ("--rm", ""),
                ("--read-only", ""),
                ("--cap-drop", "ALL"),
                ("--security-opt", "no-new-privileges"),
                ("--publish", "127.0.0.1:7080:8080"),
            ]
        )
