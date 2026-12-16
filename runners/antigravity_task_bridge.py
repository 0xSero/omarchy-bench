#!/usr/bin/env python3
"""Blind Docker-sandbox bridge for interactive agents such as Antigravity (used for the Gemini 4 Hydrogen run).

The agent drives this script through four subcommands and never sees tests/ or
solution/. Each task runs in its own ephemeral `--network=none` container and is
graded by the task's /tests/test.sh, which writes /logs/verifier/reward.txt.

    antigravity_task_bridge.py --suite v1-core list <shard_idx> <num_shards>   # ungraded task ids for a shard
    antigravity_task_bridge.py --suite v1-core start <task-id>                 # build + start container, print instruction
    antigravity_task_bridge.py --suite v1-core exec  <task-id> [cmd | stdin]   # run bash as `omarchy` in the container
    antigravity_task_bridge.py --suite v1-core grade <task-id>                 # copy tests in, grade, record, destroy

--label/--agent/--model name the run (defaults reproduce the published Gemini row).
Docker host selection works as in harbor_cli_bench.py (--docker-host / --remote-root).
"""
from __future__ import annotations

import argparse
import fcntl
import json
import shlex
import sys
import tempfile
import time
import tomllib
import uuid
from collections import defaultdict
from pathlib import Path

from common import SUITES, DockerHost, suite_paths

STATE_DIR = Path(tempfile.gettempdir()) / "omarchy_bench_bridge_state"


def summary(jsonl_path: Path, summary_path: Path, label: str, agent: str, model: str) -> dict:
    rows = [json.loads(l) for l in jsonl_path.read_text().splitlines() if l.strip()] if jsonl_path.exists() else []
    vals = list({r["slug"]: r for r in rows}.values())
    n = len(vals)
    passed = sum(int(r.get("reward", 0) == 1) for r in vals)
    by_cat: dict[str, list[int]] = defaultdict(list)
    by_diff: dict[str, list[int]] = defaultdict(list)
    for r in vals:
        by_cat[r.get("category", "unknown")].append(int(r.get("reward", 0) == 1))
        by_diff[r.get("difficulty", "unknown")].append(int(r.get("reward", 0) == 1))
    s = {
        "label": label, "agent": agent, "model": model, "completed": n, "passed": passed,
        "pass_rate": round(passed / max(1, n), 4),
        "by_category": {k: {"passed": sum(v), "total": len(v), "rate": round(sum(v) / len(v), 4)} for k, v in sorted(by_cat.items())},
        "by_difficulty": {k: {"passed": sum(v), "total": len(v), "rate": round(sum(v) / len(v), 4)} for k, v in sorted(by_diff.items())},
        "updated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
    }
    summary_path.write_text(json.dumps(s, indent=2))
    return s


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--suite", choices=SUITES, required=True)
    ap.add_argument("--label", default="gemini4_hydrogen")
    ap.add_argument("--agent", default="antigravity")
    ap.add_argument("--model", default="gemini-4-hydrogen")
    ap.add_argument("--docker-host", default=None)
    ap.add_argument("--remote-root", default=None)
    ap.add_argument("--build-timeout", type=int, default=1200)
    ap.add_argument("command", choices=["list", "start", "exec", "grade"])
    ap.add_argument("args", nargs=argparse.REMAINDER)
    a = ap.parse_args()

    tasks_root, res_dir = suite_paths(a.suite)
    res_dir.mkdir(parents=True, exist_ok=True)
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    jsonl_path = res_dir / f"{a.label}.jsonl"
    summary_path = res_dir / f"{a.label}_summary.json"
    host = DockerHost(a.docker_host, a.remote_root)

    def state_file(slug: str) -> Path:
        return STATE_DIR / f"{a.suite}__{slug}.json"

    if a.command == "list":
        shard_idx, num_shards = int(a.args[0]), int(a.args[1])
        done = set()
        if jsonl_path.exists():
            done = {json.loads(l)["slug"] for l in jsonl_path.read_text().splitlines() if l.strip()}
        slugs = sorted(p.name for p in tasks_root.iterdir() if p.is_dir())
        for i, s in enumerate(slugs):
            if i % num_shards == shard_idx and s not in done:
                print(s)
        return

    slug = a.args[0] if a.args else sys.exit("task id required")
    task_dir = tasks_root / slug
    if not task_dir.is_dir():
        sys.exit(f"Unknown task id: {slug}")
    sf = state_file(slug)

    if a.command == "start":
        if sf.exists():
            old = json.loads(sf.read_text())
            host.run(f"docker rm -f {old['cid']} >/dev/null 2>&1 || true; docker rmi -f {old['tag']} >/dev/null 2>&1 || true", timeout=60)
        tag, cid = f"oma-ag-{uuid.uuid4().hex[:8]}", f"oma-ag-{uuid.uuid4().hex[:8]}"
        setup = (f"set -e; docker build -q -t {tag} {shlex.quote(host.path(task_dir / 'environment'))} >/dev/null; "
                 f"docker run -d --rm --name {cid} --network=none --entrypoint sleep {tag} 1800 >/dev/null")
        r = host.run(setup, timeout=a.build_timeout)
        if r.returncode != 0:
            sys.exit(f"Failed to start container for {slug}: {r.stderr or r.stdout}")
        sf.write_text(json.dumps({"slug": slug, "cid": cid, "tag": tag, "started_at": time.time()}))
        print(f"=== CONTAINER READY: {slug} (isolated --network=none) ===")
        print((task_dir / "instruction.md").read_text().strip())
        return

    if not sf.exists():
        sys.exit(f"No active container for {slug}; run `start {slug}` first.")
    st = json.loads(sf.read_text())
    cid, tag = st["cid"], st["tag"]

    if a.command == "exec":
        script = " ".join(a.args[1:]) if len(a.args) > 1 else sys.stdin.read()
        r = host.run(f"docker exec -i -u omarchy -e HOME=/home/omarchy {shlex.quote(cid)} bash -lc 'bash -s'",
                     timeout=60, input_text=script)
        sys.stdout.write(r.stdout or "")
        sys.stderr.write(r.stderr or "")
        sys.exit(r.returncode)

    # grade
    elapsed = round(time.time() - st.get("started_at", time.time()), 1)
    cfg = tomllib.loads((task_dir / "task.toml").read_text())
    try:
        grade = (f"docker exec {cid} mkdir -p /tests && "
                 f"docker cp {shlex.quote(host.path(task_dir / 'tests') + '/.')} {cid}:/tests/ && "
                 f"docker exec {cid} bash /tests/test.sh >/dev/null 2>&1 || true; "
                 f"rew=$(docker exec {cid} cat /logs/verifier/reward.txt 2>/dev/null || echo 0); echo REWARD=$rew")
        r = host.run(grade, timeout=600)
        reward = next((1 if l.split("=", 1)[1].strip() == "1" else 0 for l in r.stdout.splitlines() if l.startswith("REWARD=")), 0)
        rec = {"slug": slug, "category": cfg.get("metadata", {}).get("category", "unknown"),
               "difficulty": cfg.get("metadata", {}).get("difficulty", "unknown"),
               "agent": a.agent, "model": a.model, "reward": reward, "status": "ok", "elapsed_s": elapsed}
        with open(res_dir / f".{a.label}.lock", "w") as lf:
            fcntl.flock(lf, fcntl.LOCK_EX)
            with open(jsonl_path, "a") as f:
                f.write(json.dumps(rec) + "\n")
            s = summary(jsonl_path, summary_path, a.label, a.agent, a.model)
            fcntl.flock(lf, fcntl.LOCK_UN)
        print(f"GRADED {slug}: reward={reward} ({'PASS' if reward else 'FAIL'}) | total={s['passed']}/{s['completed']} ({s['pass_rate'] * 100:.1f}%)")
    finally:
        host.run(f"docker rm -f {cid} >/dev/null 2>&1 || true; docker rmi -f {tag} >/dev/null 2>&1 || true", timeout=60)
        sf.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
