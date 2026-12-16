#!/bin/bash
set -euo pipefail
cd /tmp/v3-shard3-verify
shard=$1
case $shard in
  07|08|09) task=(tasks/oma-v3-"$shard"-*);;
  19) task=(fixes/oma-hard-19-*);;
esac
task=$(realpath "${task[0]}")
image=oma-shard3-eaba4c1c:$shard
mode=$2
case "$mode" in
build) exec docker build --network none -t "$image" "$task/environment";;
esac
docker run --rm --name "oma-shard3-eaba4c1c-$shard-$mode" --network none --runtime runc --cpus=2 --memory=2g \
  -e NVIDIA_VISIBLE_DEVICES=void -v "$task/tests:/tests:ro" -v "$task/solution:/solution:ro" \
  -v "$PWD/mutations:/mutations:ro" --entrypoint bash "$image" -ec '
test ! -e /dev/dri && test ! -e /dev/nvidiactl && test ! -e /dev/kfd
test "$(ls /sys/class/net)" = lo
case "$1" in
  oracle) bash /solution/solve.sh ;;
  untouched) ;;
  *) bash /solution/solve.sh; bash "/mutations/$2-$1.sh";;
esac
bash /tests/test.sh
printf "REWARD=%s\n" "$(cat /logs/verifier/reward.txt)"
' -- "$mode" "$shard"
