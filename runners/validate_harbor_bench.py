#!/usr/bin/env python3
"""Validate the structure of every omarchy-bench Harbor task, and optionally live-calibrate it.

Static checks (no Docker needed), per task:
  - required files: task.toml, instruction.md, environment/Dockerfile,
    solution/solve.sh, tests/test.sh (plus tests/test_outputs.py for v1-core/v2-hard)
  - task.toml parses, schema_version == "1.3", task.name is "<org>/<slug>",
    authors is a table list, environment.network_mode == "no-network"
  - instruction.md is non-trivial
  - Dockerfile base image is omarchy-sandbox:4.6 or pinned by @sha256 digest,
    and the Dockerfile has no network installs (apt-get, pacman -S, curl, wget, pip install, uvx)
  - every COPY/ADD source exists in environment/, or is an external asset
    restored by scripts/prepare_toolchains.sh / scripts/hydrate_checkouts.sh
  - solve.sh and test.sh pass `bash -n`; test.sh writes /logs/verifier/reward.txt
  - tests/*.py parse as Python
  - task names are unique across all suites

--live-oracle (needs Docker, the omarchy-sandbox:4.6 image and hydrated assets):
  builds each task with --network=none, checks that the untouched environment
  scores reward 0, runs solution/solve.sh, and checks that it then scores reward 1.

Examples:
  python3 runners/validate_harbor_bench.py                      # all suites, static
  python3 runners/validate_harbor_bench.py --suite v4-hard --require-assets
  python3 runners/validate_harbor_bench.py --suite v1-core --live-oracle --workers 4
"""
from __future__ import annotations

import argparse
import ast
import concurrent.futures
import json
import re
import subprocess
import sys
import time
import tomllib
import uuid
from pathlib import Path

from common import REPO_ROOT, SUITES, suite_paths

CORE_FILES = ["task.toml", "instruction.md", "environment/Dockerfile", "solution/solve.sh", "tests/test.sh"]
PYTEST_SUITES = {"v1-core", "v2-hard"}  # these suites grade with tests/test_outputs.py
FORBIDDEN_NET_PATTERNS = [r"\bapt-get\b", r"\bapt\s+install\b", r"\bpacman\s+-S", r"\bcurl\s+-",
                          r"\bwget\s+", r"\bpip\s+install\b", r"\buvx\s+"]
# Large upstream artifacts kept out of git; restored by the scripts named here.
EXTERNAL_ASSETS = {
    "checkout.tar.gz": "scripts/hydrate_checkouts.sh",
    "go-linux-amd64.tar.gz": "scripts/prepare_toolchains.sh",
    "go-1.27.1-linux-x64.tar.gz": "scripts/prepare_toolchains.sh",
    "node.gz": "scripts/prepare_toolchains.sh",
    "bun.gz": "scripts/prepare_toolchains.sh",
}


def dockerfile_sources(df: str) -> list[str]:
    """Return local build-context sources referenced by COPY/ADD (skips --from= stages and URLs)."""
    sources = []
    joined = re.sub(r"\\\n", " ", df)
    for line in joined.splitlines():
        parts = line.strip().split()
        if not parts or parts[0].upper() not in ("COPY", "ADD"):
            continue
        args = [p for p in parts[1:] if not p.startswith("--")]
        if any(p.startswith("--from=") for p in parts[1:]) or len(args) < 2:
            continue
        for src in args[:-1]:
            if "://" not in src:
                sources.append(src)
    return sources


def static_validate_task(suite: str, task_dir: Path, require_assets: bool) -> dict:
    errors: list[str] = []
    pending_assets: list[str] = []
    required = CORE_FILES + (["tests/test_outputs.py"] if suite in PYTEST_SUITES else [])
    for rel in required:
        if not (task_dir / rel).is_file():
            errors.append(f"missing:{rel}")
    if errors:
        return {"suite": suite, "slug": task_dir.name, "ok": False, "errors": errors}

    meta = {}
    try:
        cfg = tomllib.loads((task_dir / "task.toml").read_text())
        if str(cfg.get("schema_version")) != "1.3":
            errors.append(f"schema_version={cfg.get('schema_version')}")
        tname = cfg.get("task", {}).get("name", "")
        if not re.match(r"^[A-Za-z0-9._-]+/[A-Za-z0-9._-]+$", tname):
            errors.append(f"bad_task_name={tname}")
        authors = cfg.get("task", {}).get("authors", [])
        if not (isinstance(authors, list) and all(isinstance(a, dict) and "name" in a for a in authors)):
            errors.append("authors_must_be_table_list")
        net = cfg.get("environment", {}).get("network_mode", "")
        if net != "no-network":
            errors.append(f"network_mode={net}")
        meta = {
            "name": tname,
            "category": cfg.get("metadata", {}).get("category", ""),
            "difficulty": cfg.get("metadata", {}).get("difficulty", ""),
        }
    except Exception as e:  # noqa: BLE001
        errors.append(f"toml_error:{e}")

    if len((task_dir / "instruction.md").read_text().strip()) < 40:
        errors.append("instruction_too_short")

    env = task_dir / "environment"
    df = (env / "Dockerfile").read_text()
    first_from = next((l.strip() for l in df.splitlines() if l.strip() and not l.strip().startswith("#")), "")
    image = first_from.split()[1] if len(first_from.split()) > 1 else ""
    if not first_from.upper().startswith("FROM") or not (image.startswith("omarchy-sandbox:4.6") or "@sha256:" in image):
        errors.append(f"unpinned_base:{first_from}")
    for pat in FORBIDDEN_NET_PATTERNS:
        if re.search(pat, df):
            errors.append(f"dockerfile_net_cmd:{pat}")
    for src in dockerfile_sources(df):
        matches = list(env.glob(src.rstrip("/"))) if any(c in src for c in "*?[") else [env / src.rstrip("/")]
        if all(m.exists() for m in matches) and matches:
            continue
        if src in EXTERNAL_ASSETS:
            pending_assets.append(src)
            if require_assets:
                errors.append(f"asset_not_hydrated:{src} (run {EXTERNAL_ASSETS[src]})")
        else:
            errors.append(f"missing_build_source:{src}")

    for sh_rel in ("solution/solve.sh", "tests/test.sh"):
        r = subprocess.run(["bash", "-n", str(task_dir / sh_rel)], capture_output=True, text=True)
        if r.returncode != 0:
            errors.append(f"bash_syntax:{sh_rel}:{r.stderr.strip()[:120]}")
    if "/logs/verifier/reward.txt" not in (task_dir / "tests/test.sh").read_text():
        errors.append("test_sh_missing_reward_txt")
    for py in sorted((task_dir / "tests").rglob("*.py")):
        try:
            ast.parse(py.read_text())
        except SyntaxError as e:
            errors.append(f"py_syntax:{py.relative_to(task_dir)}:{e.lineno}")

    return {"suite": suite, "slug": task_dir.name, "ok": not errors, "errors": errors,
            "external_assets_pending": pending_assets, **meta}


def live_calibrate_one(task_dir: Path) -> dict:
    t0 = time.time()
    tag = f"oma-harbor-cal-{uuid.uuid4().hex[:8]}"
    cid = f"oma-cal-{uuid.uuid4().hex[:8]}"
    cfg = tomllib.loads((task_dir / "task.toml").read_text())
    build_timeout = int(max(120, float(cfg.get("environment", {}).get("build_timeout_sec", 120))))
    verify_timeout = int(max(90, float(cfg.get("verifier", {}).get("timeout_sec", 90))))
    try:
        rb = subprocess.run(["docker", "build", "--network=none", "-q", "-t", tag, str(task_dir / "environment")],
                            capture_output=True, text=True, timeout=build_timeout)
        if rb.returncode != 0:
            return {"slug": task_dir.name, "calibrated": False, "stage": "build", "error": (rb.stderr or rb.stdout)[-400:]}
        subprocess.run(["docker", "run", "-d", "--rm", "--name", cid, "--network=none",
                        "-v", f"{(task_dir / 'tests').resolve()}:/tests:ro",
                        "-v", f"{(task_dir / 'solution').resolve()}:/solution:ro",
                        "--entrypoint", "sleep", tag, "1800"], check=True, capture_output=True, text=True)

        def reward() -> str:
            return subprocess.run(["docker", "exec", cid, "cat", "/logs/verifier/reward.txt"],
                                  capture_output=True, text=True).stdout.strip()

        subprocess.run(["docker", "exec", cid, "bash", "/tests/test.sh"], capture_output=True, text=True,
                       errors="replace", timeout=verify_timeout)
        dirty_fail = reward() != "1"
        r_solve = subprocess.run(["docker", "exec", cid, "bash", "/solution/solve.sh"], capture_output=True,
                                 text=True, errors="replace", timeout=verify_timeout * 2)
        if r_solve.returncode != 0:
            return {"slug": task_dir.name, "calibrated": False, "stage": "solve", "dirty_fail": dirty_fail,
                    "error": (r_solve.stdout + "\n" + r_solve.stderr)[-500:]}
        r_clean = subprocess.run(["docker", "exec", cid, "bash", "/tests/test.sh"], capture_output=True,
                                 text=True, errors="replace", timeout=verify_timeout)
        clean_pass = reward() == "1" and r_clean.returncode == 0
        return {"slug": task_dir.name, "calibrated": dirty_fail and clean_pass, "dirty_fail": dirty_fail,
                "clean_pass": clean_pass, "elapsed_s": round(time.time() - t0, 1),
                "error": "" if (dirty_fail and clean_pass) else (r_clean.stdout + "\n" + r_clean.stderr)[-500:]}
    except Exception as e:  # noqa: BLE001
        return {"slug": task_dir.name, "calibrated": False, "stage": "exception", "error": str(e)}
    finally:
        subprocess.run(["docker", "rm", "-f", cid], capture_output=True)
        subprocess.run(["docker", "rmi", "-f", tag], capture_output=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--suite", choices=SUITES, action="append", help="repeatable; default: all suites")
    ap.add_argument("--require-assets", action="store_true", help="fail if external assets are not hydrated")
    ap.add_argument("--live-oracle", action="store_true")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--out", default=None, help="write a JSON report here")
    args = ap.parse_args()
    suites = args.suite or list(SUITES)

    rows, task_dirs = [], []
    for suite in suites:
        tasks_root, _ = suite_paths(suite)
        dirs = sorted(p for p in tasks_root.iterdir() if p.is_dir())
        task_dirs += dirs
        rows += [static_validate_task(suite, td, args.require_assets) for td in dirs]

    names = [r.get("name") for r in rows if r.get("name")]
    dupes = sorted({n for n in names if names.count(n) > 1})
    slugs = [r["slug"] for r in rows]
    dup_slugs = sorted({s for s in slugs if slugs.count(s) > 1})
    ok = sum(r["ok"] for r in rows)
    pending = sum(bool(r.get("external_assets_pending")) for r in rows)
    per_suite = {s: {"tasks": sum(r["suite"] == s for r in rows), "valid": sum(r["ok"] and r["suite"] == s for r in rows)}
                 for s in suites}
    for s, c in per_suite.items():
        print(f"[static] {s:8s} {c['valid']}/{c['tasks']} valid", flush=True)
    print(f"[static] total {ok}/{len(rows)} valid | duplicate names={len(dupes)} duplicate ids={len(dup_slugs)} "
          f"| tasks awaiting external assets={pending}", flush=True)
    for r in rows:
        if not r["ok"]:
            print(f"  FAIL {r['suite']}/{r['slug']}: {r['errors']}", flush=True)

    report = {"benchmark": "omarchy-bench", "harbor_schema_version": "1.3", "suites": per_suite,
              "total_tasks": len(rows), "static_valid": ok, "duplicate_names": dupes, "duplicate_ids": dup_slugs,
              "tasks_awaiting_external_assets": pending, "tasks": rows}
    status = ok == len(rows) and not dupes and not dup_slugs

    if args.live_oracle:
        print(f"[live-oracle] calibrating {len(task_dirs)} tasks with {args.workers} Docker workers...", flush=True)
        cal = []
        with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as ex:
            for res in ex.map(live_calibrate_one, task_dirs):
                cal.append(res)
                tag = "OK" if res["calibrated"] else f"FAIL({res.get('stage', 'verify')})"
                print(f"  {res['slug']:44s} {tag:14s} dirty_fail={res.get('dirty_fail')} clean_pass={res.get('clean_pass')}", flush=True)
        n_ok = sum(r["calibrated"] for r in cal)
        print(f"[live-oracle] {n_ok}/{len(cal)} calibrated", flush=True)
        report["live_oracle"] = {"total": len(cal), "calibrated": n_ok, "rows": cal}
        status = status and n_ok == len(cal)

    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(report, indent=2) + "\n")
        print(f"[report] wrote {out.resolve().relative_to(REPO_ROOT) if out.resolve().is_relative_to(REPO_ROOT) else out}")
    sys.exit(0 if status else 1)


if __name__ == "__main__":
    main()
