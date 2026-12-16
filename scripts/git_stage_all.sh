#!/usr/bin/env bash
# git_stage_all.sh — stage the complete benchmark for a commit.
#
# Some task environments vendor upstream repositories that ship their own
# .gitignore files (for example Shibumi-Shell ignores docs/mockups/ and yay
# ignores .vscode/). Nested .gitignore rules take precedence over the root
# .gitignore, so a plain `git add -A` would silently drop about 50 files that
# are part of the benchmarked environments. This script stages everything,
# force-adds task content, and checks that no task file is left untracked or
# ignored. It refuses to run while hydrated external assets are present, so
# that large toolchains and checkouts are never committed.
#
# Usage: scripts/git_stage_all.sh
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
die() { printf '[git-stage] ERROR: %s\n' "$*" >&2; exit 1; }

git rev-parse --git-dir >/dev/null 2>&1 || die "not inside a git repository (run: git init)"

hydrated="$(find suites/v4-hard/tasks -path '*/environment/*' \( -name checkout.tar.gz -o -name 'go-*.tar.gz' \
  -o -name go-linux-amd64.tar.gz -o -name node.gz -o -name bun.gz -o -name '*.part' \) -print)"
[[ -z "$hydrated" ]] || die "hydrated assets present; run scripts/prepare_toolchains.sh --clean && scripts/hydrate_checkouts.sh --clean first:
$hydrated"

git add -A
git add -f -- suites/*/tasks suites/*/manifests suites/v2-hard/errata

leftover="$(git status --porcelain --ignored --untracked-files=all -- suites | grep -E '^(\?\?|!!)' || true)"
[[ -z "$leftover" ]] || die "task files still not staged:
$leftover"

big="$(git ls-files -s | sed -E 's/^[0-9]+ ([0-9a-f]+) [0-9]+	/\1 /' \
  | git cat-file --batch-check='%(objectsize) %(rest)' | awk '$1 > 47185920')"
[[ -z "$big" ]] || die "staged files over 45 MB:
$big"

printf '[git-stage] staged %s files; no task file is ignored; no blob over 45 MB\n' "$(git ls-files | wc -l | tr -d ' ')"
