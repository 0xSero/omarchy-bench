#!/usr/bin/env bash
# hydrate_checkouts.sh — rebuild the pinned pre-fix Omarchy checkouts used by
# the six v4-hard shard-A tasks (oma-v4-a01 .. a06).
#
# Each of these tasks bakes `environment/checkout.tar.gz`: a full `git archive`
# of github.com/omacom/omarchy at the pre-fix commit (24–28 MB each, ~150 MB
# in total, all distinct). They are not stored in git. This script fetches each
# pinned commit with a shallow fetch, checks the commit's tree ID, and writes
# `git archive --format=tar.gz <commit>`. The result is byte-identical to the
# benchmarked archive; the pinned SHA-256 values below are the archive hashes
# recorded in suites/v4-hard/manifests/shard_a.json.
#
# Usage:
#   scripts/hydrate_checkouts.sh           # fetch (cached) + write + verify
#   scripts/hydrate_checkouts.sh --check   # verify materialized archives only
#   scripts/hydrate_checkouts.sh --clean   # delete materialized archives
#   scripts/hydrate_checkouts.sh --list    # print the pin table
#
# Environment:
#   OMARCHY_BENCH_CACHE   cache root (default: <repo>/.cache); bare repo at $CACHE/omarchy.git
#
# Verification contract (strongest first):
#   1. tree ID of the fetched commit == pinned fixture_tree_sha (git object integrity)
#   2. sha256(checkout.tar.gz) == pinned archive sha256 (byte-identical), or
#      if a different git version uses different gzip bytes:
#      sha256(gzip -dc checkout.tar.gz) == pinned uncompressed tar sha256 (identical content)
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CACHE="${OMARCHY_BENCH_CACHE:-$ROOT/.cache}"
GITDIR="$CACHE/omarchy.git"
REPO_URL="https://github.com/omacom/omarchy"
V4="suites/v4-hard/tasks"

# task | commit | tree | archive sha256 (tar.gz) | uncompressed tar sha256
PINS=(
  "oma-v4-a01-launcher-terminal|5dbc2cd3e9e132215727f65939c9f449956785c4|d69060a00fe34df67a670d4d3f4bb4291066729e|5d609ac19be0ca4b07aa897ac2bbf73ba9565e770157769391f4a324899d839c|95b59bbd033409646df1fc55a730c8d21ea04de3e2fce7cd584b37c99bbea07d"
  "oma-v4-a02-command-completion|9d08b1bcc840e6c36653bd7b99cf3d2ad8ab0df0|e85b30216bd6f8301dd01307dec487e13aa144b2|fc08f49241b5626dd49b3afbcf7faa3cb1df9045ef2b112212f75cddb3dde210|0563d3fba79250be448b1e16144dc6e108f8875017e3383b5b3977cad1d463dc"
  "oma-v4-a03-volume-balance|917d859e94ebefe9f7b810bdd9ee0d0d415aeb01|08cc3ae4494cf8ed7fb471a71ed19e280d8a0b76|c31bfdccb7604318301b69abfe52a495536968416fa67743144730de16eaf149|a72e3b164bd4c49d74cc087b2f8645bb3bdada1d4cbeca03a42e3c8469efea12"
  "oma-v4-a04-downgrade-boot-entries|b042b70f3e1c1cc16d861952ebda54453876f00d|0f325c30de13234832303d2ca2b1d23e6730b03c|8363ca0d45688e543b2b09f3ed7074c3c1b612d76fe9290dead1057fbad5ef3a|6fbc6bcd89ef605fc53be8882f438d0193ac6c50dedc5d4282e3e186aadb6cb9"
  "oma-v4-a05-login-migration|b4694bafb635763e7facf1a276d62f5cc1b1d154|7ae8fa8785b1893b9eeda80184cb3af1062e16e0|80c535413db101ee1c0a1608c62756b9e824da7df3cd316d6c224cf19fb718ba|753610322d890bdfe1dd9245037cfc060001003a72416e2f884dc09bc4929f13"
  "oma-v4-a06-weather-units|d75c48196a648e1de1197a6b60ee765cbafcf03d|2bf14eef97d4b5bec37b4204e05a30356e3983b6|bca7b81d1150a78c2b7b8fbe797d04228933e48c3084d79087c15ca0d49f73fe|3a2d121b8bebfe195b03091663b4f88ad589384396222ba786e9a79240a2676e"
)

sha256() {
  if command -v sha256sum >/dev/null 2>&1; then sha256sum "$1" | cut -c1-64
  else shasum -a 256 "$1" | cut -c1-64; fi
}
sha256_stdin() {
  if command -v sha256sum >/dev/null 2>&1; then sha256sum | cut -c1-64
  else shasum -a 256 | cut -c1-64; fi
}
log() { printf '[checkouts] %s\n' "$*" >&2; }
die() { printf '[checkouts] ERROR: %s\n' "$*" >&2; exit 1; }

verify_archive() { # file gz_sha tar_sha -> 0 exact, 2 content-identical, 1 bad
  local f="$1" gz="$2" tar="$3"
  [[ -f "$f" ]] || return 1
  [[ "$(sha256 "$f")" == "$gz" ]] && return 0
  [[ "$(gzip -dc "$f" | sha256_stdin)" == "$tar" ]] && return 2
  return 1
}

MODE="prepare"
case "${1:-}" in
  "" ) ;;
  --check) MODE="check" ;;
  --clean) MODE="clean" ;;
  --list)  MODE="list" ;;
  -h|--help) sed -n '2,28p' "$0"; exit 0 ;;
  *) die "unknown argument: $1" ;;
esac

cd "$ROOT"
bad=0
for row in "${PINS[@]}"; do
  IFS='|' read -r task commit tree gz tar <<<"$row"
  target="$V4/$task/environment/checkout.tar.gz"
  [[ -d "$V4/$task/environment" ]] || die "missing task environment: $V4/$task"
  case "$MODE" in
    list) printf '%s\n  repo:   %s\n  commit: %s\n  tree:   %s\n  sha256: %s\n' "$task" "$REPO_URL" "$commit" "$tree" "$gz" ;;
    clean) rm -f "$target"; log "removed $target" ;;
    check)
      rc=0; verify_archive "$target" "$gz" "$tar" || rc=$?
      case $rc in
        0) log "ok        $target (byte-identical)" ;;
        2) log "ok        $target (content-identical; gzip bytes differ)" ;;
        *) log "MISSING   $target"; bad=$((bad + 1)) ;;
      esac ;;
    prepare)
      rc=0; verify_archive "$target" "$gz" "$tar" || rc=$?
      if [[ $rc -eq 0 || $rc -eq 2 ]]; then log "ok        $target (already present)"; continue; fi
      command -v git >/dev/null || die "git is required"
      if [[ ! -d "$GITDIR" ]]; then mkdir -p "$GITDIR"; git init -q --bare "$GITDIR"; fi
      if ! git --git-dir="$GITDIR" cat-file -e "$commit^{commit}" 2>/dev/null; then
        log "fetching $commit from $REPO_URL"
        git --git-dir="$GITDIR" fetch -q --depth 1 "$REPO_URL" "$commit" || die "fetch failed for $commit"
      fi
      got_tree="$(git --git-dir="$GITDIR" rev-parse "$commit^{tree}")"
      [[ "$got_tree" == "$tree" ]] || die "tree mismatch for $commit: got $got_tree want $tree"
      git --git-dir="$GITDIR" archive --format=tar.gz "$commit" > "$target.part"
      mv "$target.part" "$target"
      rc=0; verify_archive "$target" "$gz" "$tar" || rc=$?
      case $rc in
        0) log "wrote     $target (byte-identical)" ;;
        2) log "wrote     $target (content-identical; gzip bytes differ with this git version)" ;;
        *) rm -f "$target"; die "archive verification failed for $task" ;;
      esac ;;
  esac
done

if [[ "$MODE" == "check" && $bad -gt 0 ]]; then
  die "$bad checkout archive(s) missing or invalid; run scripts/hydrate_checkouts.sh"
fi
log "done ($MODE)"
