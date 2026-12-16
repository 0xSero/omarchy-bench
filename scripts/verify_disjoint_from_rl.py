#!/usr/bin/env python3
"""Verify that omarchy-bench (held-out evaluation) is disjoint from omarchy-rl (training).

Checks, all deterministic:
  1. Task ID overlap: bench task IDs against RL release package IDs, RL task_ids,
     RL env family names, and bare slugs with the numeric prefixes removed.
  2. Exact prompt overlap: SHA-256 of the raw and of the normalized
     (NFKC + casefold + collapsed whitespace) instruction text.
  3. Near-duplicate prompts: normalized character 8-gram and word 8-gram
     Jaccard for every (bench, RL) pair, plus the longest common run of
     normalized word tokens for any pair that shares a word 8-gram.
  4. Procedural families: the same exact and n-gram checks against prompts
     sampled from every omarchy-rl env family (train seed namespace).
  5. Contamination firewall: omarchy-rl's core/firewall.py loads its pinned
     exclusion manifest. Every bench task ID and prompt hash must be in that
     manifest, every bench prompt must be BLOCKED, and every RL release prompt
     must be ALLOWED.

The report contains no absolute paths. RL paths are given relative to the RL
repository root.

Usage:
    python3 scripts/verify_disjoint_from_rl.py --rl-root ../omarchy-rl-gym
    python3 scripts/verify_disjoint_from_rl.py --rl-root ../omarchy-rl-gym --samples-per-tier 5 \\
        --out audit/disjointness_report.json
Exit status is 0 only if every check passes.
"""
from __future__ import annotations

import argparse
import contextlib
import difflib
import hashlib
import importlib
import io
import json
import re
import sys
import time
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SUITES = ("v1-core", "v2-hard", "v3-real", "v4-hard")
JACCARD_FAIL = 0.35   # same threshold the omarchy-rl firewall uses to reject a prompt
COMMON_RUN_FAIL = 25  # a shared run of >= 25 normalized tokens counts as a copied passage


def normalize(text: str) -> str:
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())


def sha(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def gram_sets(text: str) -> tuple[frozenset, frozenset]:
    """Character and word 8-gram sets, hashed the same way as omarchy-rl's firewall."""
    t = normalize(text)
    words = re.findall(r"\w+", t)
    out = []
    for seq, sep in ((t, ""), (words, " ")):
        out.append(frozenset(hashlib.sha256(sep.join(seq[i:i + 8]).encode()).digest()[:8]
                             for i in range(len(seq) - 7)))
    return out[0], out[1]


def jaccard(a: frozenset, b: frozenset) -> float:
    if not a or not b:
        return 0.0
    common = len(a & b)
    return common / (len(a) + len(b) - common)


def tokens(text: str) -> list[str]:
    return re.findall(r"\w+", normalize(text))


def longest_common_run(a: list[str], b: list[str]) -> int:
    m = difflib.SequenceMatcher(None, a, b, autojunk=False).find_longest_match(0, len(a), 0, len(b))
    return m.size


def bare_slug(task_id: str) -> str:
    """oma-core-01-foo -> foo ; oma-v4-a01-foo -> foo ; oma-rl-001-foo -> foo."""
    return re.sub(r"^oma-(?:[a-z0-9]+-)?(?:[a-d]?\d{1,3}-)", "", task_id)


def load_bench(root: Path) -> list[dict]:
    rows = []
    for suite in SUITES:
        for td in sorted((root / "suites" / suite / "tasks").iterdir()):
            if td.is_dir():
                text = (td / "instruction.md").read_text()
                rows.append({"id": td.name, "suite": suite, "prompt": text})
    return rows


def load_rl_release(rl_root: Path, release: str) -> list[dict]:
    rows = []
    for td in sorted((rl_root / "releases" / release / "tasks").iterdir()):
        if not td.is_dir():
            continue
        meta = json.loads((td / "metadata.json").read_text()) if (td / "metadata.json").exists() else {}
        rows.append({
            "id": td.name,
            "task_id": meta.get("task_id", ""),
            "env_family": meta.get("env_family", ""),
            "seed": meta.get("seed"),
            "tier": meta.get("tier"),
            "prompt": (td / "instruction.md").read_text(),
        })
    return rows


@contextlib.contextmanager
def rl_import_path(rl_root: Path):
    """Import omarchy-rl modules read-only: no bytecode is written into the RL tree."""
    old_flag, old_path = sys.dont_write_bytecode, list(sys.path)
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(rl_root))
    try:
        yield
    finally:
        sys.dont_write_bytecode = old_flag
        sys.path[:] = old_path


def sample_families(rl_root: Path, per_tier: int) -> tuple[list[str], list[dict], dict]:
    with rl_import_path(rl_root):
        registry = importlib.import_module("core.registry")
        with contextlib.redirect_stdout(io.StringIO()):
            gens = registry.discover_envs()
        samples, errors = [], {}
        for fam, gen in sorted(gens.items()):
            for tier in getattr(gen, "supported_tiers", ()):
                for seed in range(100_000, 100_000 + per_tier):
                    try:
                        inst = gen.generate(seed, tier)
                        samples.append({"family": fam, "tier": tier, "seed": seed,
                                        "task_id": inst.task_id, "prompt": inst.prompt})
                    except Exception as e:  # noqa: BLE001
                        errors[f"{fam}:t{tier}:s{seed}"] = type(e).__name__
        return sorted(gens), samples, errors


def firewall_checks(rl_root: Path, bench: list[dict], rl: list[dict]) -> dict:
    with rl_import_path(rl_root):
        fw = importlib.import_module("core.firewall")
        types = importlib.import_module("core.types")
        manifest_raw = (rl_root / "core" / "eval_exclusion_manifest.json").read_bytes()
        pin_ok = hashlib.sha256(manifest_raw).hexdigest() == fw.PIN
        gate = fw.ContaminationFirewall("train")
        data = gate.data
        excluded_ids = {s.casefold() for s in data["tasks"]} | {s.casefold() for s in data["aliases"]}
        prompt_hashes = set(data["prompts"]) | set(data["extra_prompt_hashes"])

        bench_rows = []
        for b in bench:
            neutral = types.TaskInstance(env_family="probe", seed=100_000, tier=1,
                                         task_id="probe:t1:s100000", prompt=b["prompt"])
            named = types.TaskInstance(env_family="probe", seed=100_000, tier=1,
                                       task_id=b["id"], prompt=b["prompt"])
            rn, rid = gate.check_instance(neutral), gate.check_instance(named)
            bench_rows.append({
                "id": b["id"], "suite": b["suite"],
                "id_in_manifest": b["id"].casefold() in excluded_ids,
                "prompt_hash_in_manifest": sha(b["prompt"]) in prompt_hashes,
                "blocked_by_prompt_alone": not rn.passed,
                "prompt_reasons": list(rn.reasons),
                "blocked_with_id": not rid.passed,
                "id_reasons": list(rid.reasons),
            })

        rl_rows = []
        for r in rl:
            inst = types.TaskInstance(env_family=r["env_family"] or "unknown", seed=int(r["seed"] or 100_000),
                                      tier=int(r["tier"] or 1), task_id=r["task_id"] or r["id"], prompt=r["prompt"])
            rep = gate.check_instance(inst)
            rl_rows.append({"id": r["id"], "allowed": rep.passed, "reasons": list(rep.reasons),
                            "max_jaccard_vs_manifest": round(rep.max_jaccard, 4)})

    blocked = [r for r in bench_rows if r["blocked_by_prompt_alone"] and r["blocked_with_id"]]
    return {
        "manifest_pin_verified": pin_ok,
        "manifest_sha256": fw.PIN,
        "threshold": gate.threshold,
        "bench_ids_in_manifest": sum(r["id_in_manifest"] for r in bench_rows),
        "bench_prompt_hashes_in_manifest": sum(r["prompt_hash_in_manifest"] for r in bench_rows),
        "bench_blocked": len(blocked),
        "bench_blocked_by_prompt_alone": sum(r["blocked_by_prompt_alone"] for r in bench_rows),
        "bench_total": len(bench_rows),
        "rl_release_allowed": sum(r["allowed"] for r in rl_rows),
        "rl_release_total": len(rl_rows),
        "rl_release_max_jaccard_vs_manifest": max((r["max_jaccard_vs_manifest"] for r in rl_rows), default=0.0),
        "bench_not_blocked": [r["id"] for r in bench_rows if r not in blocked],
        "bench_not_in_manifest": [r["id"] for r in bench_rows if not r["id_in_manifest"]],
        "rl_release_rejected": [{"id": r["id"], "reasons": r["reasons"]} for r in rl_rows if not r["allowed"]],
        "bench_block_reasons_histogram": _hist(x for r in bench_rows for x in r["prompt_reasons"]),
    }


def _hist(items) -> dict:
    out: dict[str, int] = {}
    for x in items:
        out[x] = out.get(x, 0) + 1
    return dict(sorted(out.items()))


def compare(bench: list[dict], others: list[dict], label: str, top: int = 5) -> dict:
    """Exact-hash and n-gram comparison of every bench prompt against every `others` prompt."""
    for row in bench + others:
        row.setdefault("_g", gram_sets(row["prompt"]))
        row.setdefault("_sha", sha(row["prompt"]))
        row.setdefault("_nsha", sha(normalize(row["prompt"])))
    raw = {r["_sha"] for r in others}
    norm = {r["_nsha"] for r in others}
    pairs = []
    shared_word8 = 0
    max_run = {"tokens": 0, "bench": None, "other": None}
    per_suite: dict[str, float] = {}
    for b in bench:
        bc, bw = b["_g"]
        for o in others:
            oc, ow = o["_g"]
            jc, jw = jaccard(bc, oc), jaccard(bw, ow)
            pairs.append((max(jc, jw), jc, jw, b["id"], o.get("id") or o.get("task_id")))
            per_suite[b["suite"]] = max(per_suite.get(b["suite"], 0.0), jc, jw)
            if bw & ow:
                shared_word8 += 1
                run = longest_common_run(tokens(b["prompt"]), tokens(o["prompt"]))
                if run > max_run["tokens"]:
                    max_run = {"tokens": run, "bench": b["id"], "other": o.get("id") or o.get("task_id")}
    pairs.sort(reverse=True)
    n = len(pairs)
    return {
        "comparison": label,
        "bench_prompts": len(bench),
        "other_prompts": len(others),
        "pairs_compared": n,
        "exact_raw_sha256_overlap": sum(b["_sha"] in raw for b in bench),
        "exact_normalized_sha256_overlap": sum(b["_nsha"] in norm for b in bench),
        "max_char8_jaccard": round(max((p[1] for p in pairs), default=0.0), 4),
        "max_word8_jaccard": round(max((p[2] for p in pairs), default=0.0), 4),
        "mean_char8_jaccard": round(sum(p[1] for p in pairs) / max(1, n), 5),
        "pairs_at_or_above_firewall_threshold": sum(p[0] >= JACCARD_FAIL for p in pairs),
        "pairs_at_or_above_0.10": sum(p[0] >= 0.10 for p in pairs),
        "pairs_sharing_any_word8gram": shared_word8,
        "longest_common_token_run": max_run,
        "max_jaccard_by_bench_suite": {k: round(v, 4) for k, v in sorted(per_suite.items())},
        "top_pairs": [{"bench": p[3], "other": p[4], "char8_jaccard": round(p[1], 4), "word8_jaccard": round(p[2], 4)}
                      for p in pairs[:top]],
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rl-root", required=True, type=Path, help="path to an omarchy-rl(-gym) checkout")
    ap.add_argument("--release", default="omarchy-rl-100-v1")
    ap.add_argument("--samples-per-tier", type=int, default=3, help="procedural prompts per family and tier")
    ap.add_argument("--out", type=Path, default=ROOT / "audit" / "disjointness_report.json")
    args = ap.parse_args()
    rl_root = args.rl_root.resolve(strict=True)
    t0 = time.time()

    bench = load_bench(ROOT)
    rl = load_rl_release(rl_root, args.release)
    families, samples, gen_errors = sample_families(rl_root, args.samples_per_tier)

    bench_ids = {b["id"] for b in bench}
    bench_slugs = {bare_slug(b["id"]) for b in bench}
    rl_ids = {r["id"] for r in rl}
    rl_task_ids = {r["task_id"] for r in rl if r["task_id"]}
    rl_slugs = {bare_slug(r["id"]) for r in rl}
    fam_set = set(families) | {r["env_family"] for r in rl if r["env_family"]}
    fam_norm = {f.replace("_", "-") for f in fam_set}
    id_checks = {
        "bench_task_ids": len(bench_ids),
        "rl_release_task_ids": len(rl_ids),
        "rl_env_families": len(families),
        "exact_id_overlap_vs_release_pkg_ids": sorted(bench_ids & rl_ids),
        "exact_id_overlap_vs_release_task_ids": sorted(bench_ids & rl_task_ids),
        "exact_id_overlap_vs_family_names": sorted((bench_ids | bench_slugs) & (fam_set | fam_norm)),
        "bare_slug_overlap": sorted(bench_slugs & rl_slugs),
    }
    release_cmp = compare(bench, rl, f"omarchy-bench (143) vs {args.release} (100 RL release tasks)")
    family_cmp = compare(bench, samples, f"omarchy-bench (143) vs procedural samples from {len(families)} RL families")
    firewall = firewall_checks(rl_root, bench, rl)

    checks = {
        "task_id_overlap_zero": not any(id_checks[k] for k in id_checks if k.startswith(("exact_", "bare_"))),
        "release_exact_prompt_overlap_zero": release_cmp["exact_raw_sha256_overlap"] == 0
        and release_cmp["exact_normalized_sha256_overlap"] == 0,
        "release_ngram_below_firewall_threshold": release_cmp["pairs_at_or_above_firewall_threshold"] == 0,
        "release_no_copied_passages": release_cmp["longest_common_token_run"]["tokens"] < COMMON_RUN_FAIL,
        "family_exact_prompt_overlap_zero": family_cmp["exact_raw_sha256_overlap"] == 0
        and family_cmp["exact_normalized_sha256_overlap"] == 0,
        "family_ngram_below_firewall_threshold": family_cmp["pairs_at_or_above_firewall_threshold"] == 0,
        "family_no_copied_passages": family_cmp["longest_common_token_run"]["tokens"] < COMMON_RUN_FAIL,
        "families_all_generated": len(families) == 50 and not gen_errors,
        "firewall_manifest_pin_verified": firewall["manifest_pin_verified"],
        "firewall_lists_all_bench_ids": firewall["bench_ids_in_manifest"] == len(bench),
        "firewall_lists_all_bench_prompt_hashes": firewall["bench_prompt_hashes_in_manifest"] == len(bench),
        "firewall_blocks_all_bench_prompts": firewall["bench_blocked"] == len(bench),
        "firewall_allows_all_rl_release_prompts": firewall["rl_release_allowed"] == len(rl),
    }
    report = {
        "schema": "omarchy-bench.disjointness.v1",
        "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "bench": {"suites": {s: sum(b["suite"] == s for b in bench) for s in SUITES}, "total": len(bench)},
        "rl": {"release": args.release, "release_tasks": len(rl), "env_families": len(families),
               "procedural_samples": len(samples), "samples_per_tier": args.samples_per_tier,
               "generation_errors": gen_errors,
               "inputs": [f"releases/{args.release}/tasks/*/instruction.md", "envs/**.py (via core.registry)",
                          "core/firewall.py", "core/eval_exclusion_manifest.json"]},
        "thresholds": {"ngram_jaccard_fail": JACCARD_FAIL, "common_token_run_fail": COMMON_RUN_FAIL},
        "id_overlap": id_checks,
        "release_prompt_overlap": release_cmp,
        "family_prompt_overlap": family_cmp,
        "firewall": firewall,
        "checks": checks,
        "passed": all(checks.values()),
        "elapsed_s": round(time.time() - t0, 1),
    }
    text = json.dumps(report, indent=2) + "\n"
    for leak in (str(Path.home()), str(rl_root), str(ROOT)):
        text = text.replace(leak, "<redacted>")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(text)
    for k, v in checks.items():
        print(f"  {'PASS' if v else 'FAIL'}  {k}")
    print(f"[disjointness] {'PASSED' if report['passed'] else 'FAILED'} -> {args.out.name} ({report['elapsed_s']}s)")
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
