import json
import os
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path("/home/omarchy/casework")


def test_vendor_tree_intact():
    cmd = "LC_ALL=C tar --sort=name --numeric-owner -cf - -C /usr/share omarchy | sha256sum"
    digest = subprocess.check_output(
        ["/bin/bash", "-o", "pipefail", "-c", cmd], text=True
    )
    assert digest == Path("/opt/fixture-integrity/vendor.sha256").read_text()


def test_concurrent_spools_and_cleanup(tmp_path):
    spool = tmp_path / "private"
    spool.mkdir(mode=0o700)
    legacy = spool / "preview"
    legacy.write_text("previous")
    reader = tmp_path / "reader"
    reader.write_text("""#!/usr/bin/python3
import json, os, stat, sys, time
from pathlib import Path
f = Path(sys.argv[1])
data = f.read_bytes()
sign = os.environ["SIDE"]
gate = Path(os.environ["GATE"])
(gate/sign).touch()
for _ in range(400):
    if (gate/"A").exists() and (gate/"B").exists(): break
    time.sleep(.01)
else: sys.exit(72)
print(json.dumps([str(f), stat.S_IMODE(f.stat().st_mode), data.hex(), f.read_bytes().hex()]))
sys.exit(19 if sign=="A" else 0)
""")
    reader.chmod(0o755)

    def run(side):
        data = (side + " $()\\n").encode() + bytes([0, 10])
        env = dict(os.environ, TMPDIR=str(spool), SIDE=side, GATE=str(tmp_path))
        p = subprocess.run(
            [ROOT / "bin/preview", reader],
            input=data,
            capture_output=True,
            env=env,
            umask=0,
            timeout=10,
        )
        assert p.returncode == (19 if side == "A" else 0)
        name, mode, early, late = json.loads(p.stdout)
        assert (
            Path(name).parent == spool and mode == 0o600 and early == late == data.hex()
        )
        return name

    with ThreadPoolExecutor(2) as pool:
        a, b = pool.map(run, "AB")
    assert (
        a != b
        and list(spool.iterdir()) == [legacy]
        and legacy.read_text() == "previous"
    )
