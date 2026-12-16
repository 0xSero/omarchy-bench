"""Reproduce the two offline trials per scenario after building the six local images."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import re
import subprocess

STAGE = Path("/tmp/v4-sharda-verify")
EVIDENCE = STAGE / "manifests/shard_a_evidence"

CHECK_ISOLATION = """set -eu
for device in /dev/dri /dev/nvidia* /var/run/docker.sock; do
  test ! -e "$device"
done
test "$(ls /sys/class/net)" = lo
findmnt -no OPTIONS -T /tests | tr ',' '\\n' | grep -Fxq ro
echo 'CPU-only, loopback-only, read-only tests, no Docker socket'
"""

VERIFY = """
set +e
bash /tests/test.sh
status=$?
reward=$(cat /logs/verifier/reward.txt) || exit 98
echo "TEST_EXIT=$status REWARD=$reward"
exit "$status"
"""


def cases():
    for task in sorted((STAGE / "tasks").glob("oma-v4-a*")):
        patches = sorted((EVIDENCE / "mutations").glob(f"{task.name}-*.patch"))
        if len(patches) != 3:
            raise ValueError(f"{task.name} needs three independent mutations")
        repairs = [("baseline", None), ("oracle", task / "solution/solve.sh")]
        for patch in patches:
            repairs.append((patch.stem.removeprefix(task.name + "-"), patch))
        for mode, repair in repairs:
            for repeat in (1, 2):
                yield task, mode, repair, repeat


def trial(case):
    task, mode, repair, repeat = case
    name = f"{task.name}-{mode}-{repeat}"
    args = [
        "timeout", "170", "docker", "run", "--rm", "--init", "--pull=never",
        "--name", name, "--runtime=runc", "--network=none", "--cpus=1",
        "--memory=1g", "--pids-limit=180", "--cap-drop=NET_RAW",
        "--security-opt=no-new-privileges", "-v", f"{task}/tests:/tests:ro",
    ]
    setup = ""
    if repair:
        args.extend(["-v", f"{repair}:/repair:ro"])
        setup = "runuser -u omarchy -- bash /repair\n" if mode == "oracle" else (
            "runuser -u omarchy -- git apply --whitespace=nowarn /repair\n"
        )
    args.extend([task.name + ":verify", "bash", "-c", CHECK_ISOLATION + setup + VERIFY])
    result = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=180)
    (EVIDENCE / (name + ".log")).write_bytes(result.stdout)
    matched = re.search(rb"^TEST_EXIT=(\d+) REWARD=([01])$", result.stdout, re.MULTILINE)
    reward = int(mode == "oracle")
    expected = (1 - reward, reward)
    actual = tuple(map(int, matched.groups())) if matched else None
    print(name, actual, flush=True)
    return actual == expected and result.returncode == expected[0]


if __name__ == "__main__":
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(trial, cases()))
    raise SystemExit(0 if len(results) == 60 and all(results) else 1)
