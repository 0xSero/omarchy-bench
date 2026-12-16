#!/bin/bash
set -euo pipefail
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
export HOME=$tmp XDG_CONFIG_HOME=$tmp/config XDG_STATE_HOME=$tmp/state OMARCHY_TIME_MACHINE_QUIET=1
cli=/home/omarchy/omarchy-time-machine/bin/omarchy-time-machine
cfg=$XDG_CONFIG_HOME/omarchy-time-machine/config.json
state=$XDG_STATE_HOME/omarchy-time-machine
mkdir -p "$(dirname "$cfg")" "$tmp/source" "$tmp/bin"
export ARGV_LOG=$tmp/argv REAL_RESTIC=$(command -v restic)
cat > "$tmp/bin/restic" <<'SH'
#!/bin/bash
jq -cn --args '$ARGS.positional' -- "$@" >> "$ARGV_LOG"
exec "$REAL_RESTIC" "$@"
SH
chmod +x "$tmp/bin/restic"
export PATH="$tmp/bin:$PATH"
echo document > "$tmp/source/test.txt"
jq -n --arg src "$tmp/source" --arg repo "$tmp/repo" '{version:1,source:$src,retention:{hourly:8,last:3,within:"1d2h"},destinations:[{name:"vault",repository:$repo,retention:{hourly:4}}]}' > "$cfg"
cp "$cfg" "$tmp/original"
printf 'test-only\n' | "$cli" key set --dest vault
"$cli" init --dest vault
backup() { "$cli" backup --dest vault; }
backup > "$tmp/output"
good_log=$("$cli" log --dest vault)
cp "$good_log" "$tmp/previous"
for retry in 1 2; do
  : > "$ARGV_LOG"
  backup > "$tmp/output"
  jq -se 'map(select(index("forget"))) | length == 1 and (.[0] | . as $a | all(["hourly","4"],["last","3"],["within","1d2h"],["daily","7"]; . as $pair | [$a[] | select(. == "--keep-" + $pair[0])] == ["--keep-" + $pair[0]] and $a[($a|index("--keep-"+$pair[0]))+1] == $pair[1]))' "$ARGV_LOG" >/dev/null
done
echo 'ok - repeated forget uses each effective optional rule once'
success=$(jq -er '.destinations.vault.last_success_at' "$state/status.json")
failed() {
  local pattern=$1 log
  log=$("$cli" log --dest vault)
  jq -e --arg s "$success" --arg reason "$pattern" --arg log "$log" '.destinations.vault | .last_success_at == $s and .last_run.result == "failed" and .last_run.log_file == $log and (.last_run.error|test($reason;"i"))' "$state/status.json" >/dev/null
  jq -e '.state == "failed"' "$state/progress-vault.json" >/dev/null
  grep -Ei "$pattern" "$log" >/dev/null
  cmp "$tmp/previous" "$good_log"
}
mv "$tmp/source" "$tmp/unmounted"
: > "$ARGV_LOG"
for n in 1 2; do
  if backup > "$tmp/error" 2>&1; then exit 1; fi
  failed 'source.*(exist|mount)|missing.*source'
  current=$("$cli" log --dest vault)
  if [[ $n == 1 ]]; then prior=$current; cp "$prior" "$tmp/first"; else [[ $prior != "$current" ]]; cmp "$prior" "$tmp/first"; fi
done
[[ ! -s $ARGV_LOG ]]
echo 'ok - missing mount and retry preserve prior logs and last success before restic starts'
mv "$tmp/unmounted" "$tmp/source"
mv "$(dirname "$cfg")/vault.key" "$tmp/locked"
if backup > "$tmp/error" 2>&1; then exit 1; fi
failed 'key|password'
[[ ! -s $ARGV_LOG ]]
mv "$tmp/locked" "$(dirname "$cfg")/vault.key"
echo 'ok - unavailable unlock key records a terminal failure'
jq --arg cmd "touch '$tmp/entered'; while [ ! -e '$tmp/resume' ]; do sleep 0.02; done" '.destinations[0].pre_command=$cmd' "$cfg" > "$tmp/next"
mv "$tmp/next" "$cfg"
"$cli" backup --dest vault > "$tmp/interrupted" 2>&1 &
pid=$!
for ((i=0;i<200;i++)); do [[ -e $tmp/entered ]] && break; sleep 0.025; done
[[ -e $tmp/entered ]]
kill -TERM "$pid"
touch "$tmp/resume"
if wait "$pid"; then exit 1; fi
failed 'interrupt|SIGTERM|terminated|cancel'
[[ ! -s $ARGV_LOG ]]
echo 'ok - SIGTERM during preparation records failure and reason'
cp "$tmp/original" "$cfg"
backup > "$tmp/output"
jq -e '.destinations.vault.last_run.result == "ok"' "$state/status.json" >/dev/null
cmp "$tmp/previous" "$good_log"
echo 'ok - recovery preserves the original successful log'
