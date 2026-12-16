#!/usr/bin/env bash
# prepare_toolchains.sh — restore the vendored offline toolchains that some
# v4-hard task environments COPY/ADD at docker-build time.
#
# These archives are large upstream release artifacts (40–72 MB each, and the
# same archive was vendored into several tasks). They are not stored in git so
# the repository stays small and has no file over GitHub's size limits. This
# script downloads each artifact once from its pinned upstream URL, checks its
# SHA-256, and writes it into every task that needs it under the exact
# filename the task's Dockerfile expects. Task Dockerfiles are unchanged.
#
# Usage:
#   scripts/prepare_toolchains.sh            # download (cached) + materialize + verify
#   scripts/prepare_toolchains.sh --check    # verify materialized files only (no network)
#   scripts/prepare_toolchains.sh --clean    # delete materialized files (git-clean state)
#   scripts/prepare_toolchains.sh --list     # print the pinned asset table
#
# Environment:
#   OMARCHY_BENCH_CACHE   download cache (default: <repo>/.cache/toolchains)
#
# Verification contract:
#   * go-*.tar.gz : the materialized file is the upstream archive, byte-identical.
#                   Its SHA-256 must equal the pin, which matches the archive
#                   that was benchmarked.
#   * node.gz/bun.gz : the Dockerfile runs `gzip -dc` on these files. The
#                   decompressed executable must equal the pinned executable
#                   SHA-256, which matches the benchmarked binary. The .gz
#                   container bytes depend on the local gzip implementation
#                   and are not pinned.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CACHE="${OMARCHY_BENCH_CACHE:-$ROOT/.cache/toolchains}"
V4="suites/v4-hard/tasks"

# id | kind | upstream url | upstream sha256 | member-in-archive | executable sha256 | target file name | tasks...
ASSETS=(
  "go-1.26.7|raw|https://github.com/actions/go-versions/releases/download/1.26.7-32325178046/go-1.26.7-linux-x64.tar.gz|169cc8d36d5d94d5eaf121297d6be6ef407dc2c3fc5e776f2c6915cb94f9dc24|-|-|go-linux-amd64.tar.gz|oma-v4-b05-clipboard-history oma-v4-b06-desktop-visibility"
  "go-1.27.1|raw|https://github.com/actions/go-versions/releases/download/1.27.1-33583469715/go-1.27.1-linux-x64.tar.gz|6f00fbc5b337fbf00581b7ced382fecdc4fa9493aef971277652a25f7aa14c6e|-|-|go-1.27.1-linux-x64.tar.gz|oma-v4-c02-yay-repository-priority oma-v4-c03-fzf-highlight-order"
  "node-22.24.0|gz-from-tgz|https://github.com/actions/node-versions/releases/download/22.24.0-48338058216/node-22.24.0-linux-x64.tar.gz|b66ad78c49f585ad681043b560a050821249d567aa3a0af8b38d6b4987677506|./bin/node|72e21d4997cdf1d1b4046a02d2d8556a5efae6d1d734d077674bc6b1e83a117e|node.gz|oma-v4-d01-portrait-preview oma-v4-d02-terminal-badge-ownership oma-v4-d03-trackpad-identity oma-v4-d05-display-preview-handoff"
  "bun-1.3.5|gz-from-zip|https://github.com/oven-sh/bun/releases/download/bun-v1.3.5/bun-linux-x64.zip|7051d86a924aefea3e0b96213b5fd8f79c0793f9cae6534233e627e5c3db4669|bun-linux-x64/bun|a56093cbdd2efc7290a744ccc39971dcc4be52c5732be15c7fb1465cc119c8de|bun.gz|oma-v4-d04-desktop-history-privacy"
)

sha256() {
  if command -v sha256sum >/dev/null 2>&1; then sha256sum "$1" | cut -c1-64
  else shasum -a 256 "$1" | cut -c1-64; fi
}
sha256_stdin() {
  if command -v sha256sum >/dev/null 2>&1; then sha256sum | cut -c1-64
  else shasum -a 256 | cut -c1-64; fi
}
log() { printf '[toolchains] %s\n' "$*" >&2; }
die() { printf '[toolchains] ERROR: %s\n' "$*" >&2; exit 1; }

verify_target() { # kind target upstream_sha exe_sha
  local kind="$1" target="$2" up="$3" exe="$4"
  [[ -f "$target" ]] || return 1
  if [[ "$kind" == "raw" ]]; then
    [[ "$(sha256 "$target")" == "$up" ]]
  else
    [[ "$(gzip -dc "$target" | sha256_stdin)" == "$exe" ]]
  fi
}

fetch() { # url sha dest
  local url="$1" want="$2" dest="$3"
  if [[ -f "$dest" && "$(sha256 "$dest")" == "$want" ]]; then return 0; fi
  mkdir -p "$(dirname "$dest")"
  log "downloading $url"
  curl -fL --retry 3 --connect-timeout 20 -o "$dest.part" "$url" || die "download failed: $url"
  local got; got="$(sha256 "$dest.part")"
  [[ "$got" == "$want" ]] || { rm -f "$dest.part"; die "sha256 mismatch for $url: got $got want $want"; }
  mv "$dest.part" "$dest"
}

materialize() { # kind archive member exe_sha out
  local kind="$1" archive="$2" member="$3" exe="$4" out="$5" tmp
  tmp="$(mktemp -d)"
  case "$kind" in
    raw) cp "$archive" "$out.part" ;;
    gz-from-tgz)
      tar -xzf "$archive" -C "$tmp" "$member"
      [[ "$(sha256 "$tmp/$member")" == "$exe" ]] || die "executable sha256 mismatch in $archive:$member"
      gzip -n -9 -c "$tmp/$member" > "$out.part" ;;
    gz-from-zip)
      command -v unzip >/dev/null || die "unzip is required"
      unzip -q -o "$archive" "$member" -d "$tmp"
      [[ "$(sha256 "$tmp/$member")" == "$exe" ]] || die "executable sha256 mismatch in $archive:$member"
      gzip -n -9 -c "$tmp/$member" > "$out.part" ;;
    *) die "unknown kind $kind" ;;
  esac
  rm -rf "$tmp"
  mv "$out.part" "$out"
}

MODE="prepare"
case "${1:-}" in
  "" ) ;;
  --check) MODE="check" ;;
  --clean) MODE="clean" ;;
  --list)  MODE="list" ;;
  -h|--help) sed -n '2,30p' "$0"; exit 0 ;;
  *) die "unknown argument: $1" ;;
esac

cd "$ROOT"
missing=0
for row in "${ASSETS[@]}"; do
  IFS='|' read -r id kind url up member exe fname tasks <<<"$row"
  if [[ "$MODE" == "list" ]]; then
    printf '%s\n  url:      %s\n  sha256:   %s\n  exe sha:  %s\n  file:     %s\n  tasks:    %s\n' "$id" "$url" "$up" "$exe" "$fname" "$tasks"
    continue
  fi
  archive="$CACHE/$id/$(basename "$url")"
  fetched=0
  first=""
  for task in $tasks; do
    target="$V4/$task/environment/$fname"
    [[ -d "$V4/$task/environment" ]] || die "missing task environment: $V4/$task"
    case "$MODE" in
      clean) rm -f "$target"; log "removed $target" ;;
      check)
        if verify_target "$kind" "$target" "$up" "$exe"; then log "ok      $target"
        else log "MISSING $target"; missing=$((missing + 1)); fi ;;
      prepare)
        if verify_target "$kind" "$target" "$up" "$exe"; then log "ok      $target (already present)"; continue; fi
        if [[ -n "$first" ]]; then
          cp "$first" "$target.part" && mv "$target.part" "$target"   # same artifact, already verified
        else
          if [[ $fetched -eq 0 ]]; then fetch "$url" "$up" "$archive"; fetched=1; fi
          materialize "$kind" "$archive" "$member" "$exe" "$target"
        fi
        verify_target "$kind" "$target" "$up" "$exe" || die "verification failed for $target"
        first="$target"
        log "wrote   $target" ;;
    esac
  done
done

if [[ "$MODE" == "check" && $missing -gt 0 ]]; then
  die "$missing toolchain file(s) missing or invalid; run scripts/prepare_toolchains.sh"
fi
log "done ($MODE)"
