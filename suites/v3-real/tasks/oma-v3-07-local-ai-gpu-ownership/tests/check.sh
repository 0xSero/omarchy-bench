#!/bin/bash
set -euo pipefail
tmp=$(mktemp -d)
trap '[[ -z ${server:-} ]] || kill "$server" 2>/dev/null; rm -rf "$tmp"' EXIT
export HOME=$tmp/home LOCAL_AI_SYSFS=$tmp/sys WAKE_TRACE=$tmp/wakes PATH=/tests/fixtures/bin:$PATH
export XDG_RUNTIME_DIR=$tmp/runtime OMARCHY_DOCKER_SOCKET=$tmp/docker.sock QT_QUICK_BACKEND=software QT_QPA_PLATFORM=offscreen
mkdir -pm 700 "$XDG_RUNTIME_DIR"
mkdir -p "$HOME/.cache/omarchy/local-ai/v4" "$LOCAL_AI_SYSFS/bus/pci/devices"
touch "$OMARCHY_DOCKER_SOCKET" "$WAKE_TRACE"
bash /tests/fixtures/devices-test.sh
catalog="$HOME/.cache/omarchy/local-ai/v4/recipes.json"
cp /tests/fixtures/catalog.json "$catalog"
touch -d 'next year' "$catalog"
deployment=$HOME/.local/state/omarchy/local-ai/deploy/local-model
mkdir -p "$deployment"
python3 /tests/fixtures/health.py "$tmp/port" 2>"$tmp/health" &
server=$!
for ((i=0;i<100;i++)); do [[ -s $tmp/port ]] && break; sleep .02; done
jq -n --argjson port "$(cat "$tmp/port")" --arg at "$(date -Is)" '{id:"local-model",keys:["nvidia:1"],port:$port,startedAt:$at,agent:"pi"}' > "$deployment/config.json"
echo '{"state":"ready","percent":100}' > "$deployment/status.json"
touch "$deployment/private"
for n in 01 02 03 04 05; do
  slot="$LOCAL_AI_SYSFS/bus/pci/devices/0000:$n:00.0"
  mkdir -p "$slot/power"
  echo 0x10de > "$slot/vendor"
  echo 0x030200 > "$slot/class"
  echo active > "$slot/power/runtime_status"
done
echo suspended > "$slot/power/runtime_status"
cli=/home/omarchy/omarchy-local-ai/bin/omarchy-local-ai
"$cli" snapshot > "$tmp/mixed.json"
if [[ -s $WAKE_TRACE ]]; then cat "$WAKE_TRACE"; echo 'FAIL sleeping GPU was probed'; exit 1; fi
jq -e '.readiness.state == "ready" and ([.gpus[]|select(.backend=="nvidia")]|length)==5 and ([.deployments[]|select(.name=="Maple Chat" and .keys==["nvidia:1"] and .state=="ready")]|length)==1' "$tmp/mixed.json" >/dev/null
jq -e '[.kinds[].free[]]==["nvidia:0"] and ([.kinds[].taken[]]|sort)==["nvidia:2","nvidia:3"]' "$tmp/mixed.json" >/dev/null
jq -e 'def words: [.. | strings] | join(" ");
  def card($id): .gpus[] | select(.key == $id) | words;
  (card("nvidia:0") | test("free|available";"i")) and
  (card("nvidia:1") | contains("Maple Chat")) and
  (card("nvidia:2") | contains("render-team")) and
  (card("nvidia:3") | contains("denoise"))' "$tmp/mixed.json" >/dev/null
echo 'ok - mixed live CLI snapshot keeps free, managed and external allocations on their cards without waking the suspended board'
bash /tests/fixtures/panel.sh "$tmp/mixed.json" "$tmp/panel"
rm -r "$deployment"
for state in "$LOCAL_AI_SYSFS"/bus/pci/devices/*/power/runtime_status; do echo suspended > "$state"; done
"$cli" snapshot > "$tmp/asleep.json"
[[ ! -s $WAKE_TRACE ]]
jq -e '([.gpus[]|select(.backend=="nvidia")]|length)==5 and ([.kinds[].free[]]|length)==0' "$tmp/asleep.json" >/dev/null
echo 'ok - all-suspended CLI poll keeps every card and makes no management query'
cp /tests/fixtures/Sleeping.qml "$tmp/panel/Sleeping.qml"
{ printf 'var snapshot = '; cat "$tmp/asleep.json"; } > "$tmp/panel/Snapshot.js"
QT_FORCE_STDERR_LOGGING=1 timeout 8 qml6 "$tmp/panel/Sleeping.qml" > "$tmp/sleep-output" 2>&1 || { cat "$tmp/sleep-output"; exit 1; }
cat "$tmp/sleep-output"
grep -q MODEL_SLEEP_PASS "$tmp/sleep-output"
