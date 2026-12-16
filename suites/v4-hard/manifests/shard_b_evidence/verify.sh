#!/bin/bash
set -euo pipefail
stage=/tmp/v4-shardb-verify
cd "$stage"
id=$1
mode=$2
trial=${3:-1}
ev=manifests/shard_b_evidence
mkdir -p "$ev"
tag="$id:shardb"
t="$stage/tasks/$id"
if [[ $mode == build ]]; then
    start=$SECONDS
    DOCKER_BUILDKIT=0 timeout 580 docker build --network=none --pull=false --rm --force-rm -t "$tag" "$t/environment" >"$ev/$id-build.log" 2>&1
    image=$(timeout 10 docker image inspect --format '{{.Id}}' "$tag")
    echo "build_seconds=$((SECONDS-start)) image=$image" >>"$ev/$id-build.log"
    exit
fi
input=/dev/null
case "$mode" in
    oracle) input="$t/solution/solve.sh" ;;
    baseline) ;;
    *) input="$ev/mutations/$id/$mode.patch" ;;
esac
image=$(timeout 10 docker image inspect --format '{{.Id}}' "$tag")
name="$id-$mode-$trial"
log="$ev/$name.log"
trap 'timeout 15 docker rm -f "$name" >/dev/null 2>&1 || true' EXIT
echo "host=$(hostname) case=$mode repetition=$trial image=$image" > "$log"
set +e
timeout 330 docker run -i --rm --init --name "$name" --pull=never --runtime=runc --network=none \
    --cpus=2 --memory=2g --pids-limit=220 --security-opt no-new-privileges \
    -v "$t/tests:/tests:ro" "$tag" bash -ec '
    case "$1" in
        oracle) runuser -u omarchy -- bash -se ;;
        baseline) ;;
        *) runuser -u omarchy -- git apply - ;;
    esac
    rc=0
    bash /tests/test.sh </dev/null || rc=$?
    echo verifier_exit=$rc
    echo reward=$(cat /logs/verifier/reward.txt)
    ' -- "$mode" <"$input" >>"$log" 2>&1
status=$?
set -e
echo "docker_exit=$status image=$image" >>"$log"
tail -6 "$log"
[[ $status == 0 ]]
case "$mode" in oracle) grep -qx reward=1 "$log";; *) grep -qx reward=0 "$log";; esac
